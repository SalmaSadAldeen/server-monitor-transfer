"""Secure, streaming storage of files in one flat directory.

All methods that touch the disk run in worker threads so that the event loop
is never blocked.
"""

import errno
import logging
import mimetypes
import os
import shutil
import stat
import tempfile
import unicodedata
from collections.abc import AsyncIterable
from datetime import UTC, datetime
from pathlib import Path

from anyio import CapacityLimiter, to_thread

from app.core.errors import (
    FileConflictError,
    FileOperationError,
    FileTooLargeError,
    InsufficientStorageError,
    InvalidFilenameError,
    NotFoundError,
)
from app.schemas.files import FileDownloadInfo, FileInfo

logger = logging.getLogger(__name__)

MAX_FILENAME_BYTES = 255
MIN_FREE_BYTES = 100 * 1024 * 1024  # never fill the disk completely
FORBIDDEN_CHARS = frozenset('/\\<>:"|?*')
# Device names that are special on Windows (used for local development)
RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"{prefix}{n}" for prefix in ("COM", "LPT") for n in range(1, 10)}
)


def validate_filename(name: str) -> str:
    """Accept a plain file name only. Unsafe names are rejected, not rewritten."""
    if (
        not name
        or name.startswith(".")  # also covers "." and ".."
        or name.endswith((".", " "))
        or any(c in FORBIDDEN_CHARS for c in name)
        or any(unicodedata.category(c) in ("Cc", "Cs") for c in name)
        or len(name.encode("utf-8", errors="replace")) > MAX_FILENAME_BYTES
        or name.split(".")[0].rstrip().upper() in RESERVED_NAMES
    ):
        raise InvalidFilenameError()
    return name


def _storage_error(exc: OSError) -> FileOperationError:
    if exc.errno in (errno.ENOSPC, errno.EDQUOT):
        return InsufficientStorageError()
    logger.error("Storage error", exc_info=exc)
    return FileOperationError()


def _to_info(name: str, stats: os.stat_result) -> FileInfo:
    return FileInfo(
        name=name,
        size_bytes=stats.st_size,
        modified_at=datetime.fromtimestamp(stats.st_mtime, tz=UTC),
    )


class FileService:
    def __init__(
        self,
        upload_dir: Path,
        tmp_dir: Path,
        max_upload_size: int,
        max_concurrent_uploads: int = 2,
    ) -> None:
        self.upload_dir = upload_dir
        self.tmp_dir = tmp_dir
        self.max_upload_size = max_upload_size
        self._upload_slots = CapacityLimiter(max_concurrent_uploads)

    # ----- public API -----

    async def upload(
        self,
        filename: str,
        chunks: AsyncIterable[bytes],
        content_length: int | None = None,
    ) -> FileInfo:
        """Stream chunks to a temporary file, then publish it without overwriting."""
        name = validate_filename(filename)
        if content_length is not None and content_length > self.max_upload_size:
            raise FileTooLargeError()

        async with self._upload_slots:
            tmp_path: Path | None = None
            try:
                fd, tmp_path = await to_thread.run_sync(
                    self._prepare_upload, name, content_length or 0
                )
                # A plain file object closes reliably even if the request is cancelled
                with os.fdopen(fd, "wb") as handle:
                    await self._write_chunks(handle, chunks)
                return await to_thread.run_sync(self._publish, tmp_path, name)
            except OSError as exc:
                raise _storage_error(exc) from exc
            finally:
                if tmp_path is not None:
                    self._discard(tmp_path)

    async def get_download(self, filename: str) -> tuple[Path, FileDownloadInfo]:
        """Return a verified path (for FileResponse, which streams it) and metadata."""
        return await to_thread.run_sync(self._get_download, filename)

    async def list_files(self) -> list[FileInfo]:
        return await to_thread.run_sync(self._list_files)

    async def delete(self, filename: str) -> None:
        await to_thread.run_sync(self._delete, filename)

    # ----- internals -----

    async def _write_chunks(self, handle, chunks: AsyncIterable[bytes]) -> None:
        received = 0
        async for chunk in chunks:
            received += len(chunk)
            if received > self.max_upload_size:  # never trust Content-Length
                raise FileTooLargeError()
            await to_thread.run_sync(handle.write, chunk)
        await to_thread.run_sync(handle.flush)
        await to_thread.run_sync(os.fsync, handle.fileno())

    def _prepare_upload(self, name: str, expected_size: int) -> tuple[int, Path]:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        if os.path.lexists(self.upload_dir / name):
            raise FileConflictError()
        if shutil.disk_usage(self.tmp_dir).free < expected_size + MIN_FREE_BYTES:
            raise InsufficientStorageError()
        fd, path = tempfile.mkstemp(dir=self.tmp_dir, suffix=".part")
        return fd, Path(path)

    def _publish(self, tmp_path: Path, name: str) -> FileInfo:
        target = self.upload_dir / name
        try:
            os.link(tmp_path, target)  # atomic, and fails if the name exists
        except FileExistsError as exc:
            raise FileConflictError() from exc
        return _to_info(name, target.stat())

    def _discard(self, tmp_path: Path) -> None:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove temporary file %s", tmp_path)

    def _existing_file(self, filename: str) -> tuple[Path, os.stat_result]:
        path = self.upload_dir / validate_filename(filename)
        try:
            stats = path.lstat()  # do not follow symlinks
        except FileNotFoundError as exc:
            raise NotFoundError("File not found.") from exc
        except OSError as exc:
            raise _storage_error(exc) from exc
        if not stat.S_ISREG(stats.st_mode):
            raise NotFoundError("File not found.")
        return path, stats

    def _get_download(self, filename: str) -> tuple[Path, FileDownloadInfo]:
        path, stats = self._existing_file(filename)
        media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        info = _to_info(path.name, stats)
        return path, FileDownloadInfo(**info.model_dump(), media_type=media_type)

    def _list_files(self) -> list[FileInfo]:
        files: list[FileInfo] = []
        try:
            self.upload_dir.mkdir(parents=True, exist_ok=True)
            with os.scandir(self.upload_dir) as entries:
                for entry in entries:
                    try:
                        if not entry.is_file(follow_symlinks=False):
                            continue
                        validate_filename(entry.name)
                        files.append(_to_info(entry.name, entry.stat()))
                    except (FileNotFoundError, InvalidFilenameError):
                        continue  # deleted meanwhile, or not manageable by us
        except OSError as exc:
            raise _storage_error(exc) from exc
        return sorted(files, key=lambda f: f.name.casefold())

    def _delete(self, filename: str) -> None:
        path, _ = self._existing_file(filename)
        try:
            path.unlink()
        except FileNotFoundError as exc:
            raise NotFoundError("File not found.") from exc
        except OSError as exc:
            raise _storage_error(exc) from exc
