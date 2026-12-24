"""Authenticated file endpoints."""

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import FileResponse
from starlette.requests import ClientDisconnect

from app.api.deps import FileServiceDep, get_current_user
from app.core.errors import FileOperationError
from app.schemas.files import FileDeleteResponse, FileListResponse, FileUploadResponse

router = APIRouter(
    prefix="/files", tags=["files"], dependencies=[Depends(get_current_user)]
)


class UploadInterruptedError(FileOperationError):
    status_code = 400
    code = "upload_interrupted"
    message = "The upload was interrupted."


@router.get("", response_model=FileListResponse)
async def list_files(service: FileServiceDep) -> FileListResponse:
    files = await service.list_files()
    return FileListResponse(
        files=files,
        total_count=len(files),
        total_size_bytes=sum(f.size_bytes for f in files),
        max_upload_size_bytes=service.max_upload_size,
    )


@router.put(
    "/{filename}",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        }
    },
)
async def upload_file(
    filename: str, request: Request, service: FileServiceDep
) -> FileUploadResponse:
    """The file is the raw request body, streamed to disk."""
    header = request.headers.get("content-length", "")
    content_length = int(header) if header.isdecimal() else None
    try:
        info = await service.upload(filename, request.stream(), content_length)
    except ClientDisconnect as exc:
        raise UploadInterruptedError() from exc
    return FileUploadResponse(file=info)


@router.get("/{filename}", response_class=FileResponse)
async def download_file(filename: str, service: FileServiceDep) -> FileResponse:
    path, info = await service.get_download(filename)
    return FileResponse(  # streams the file in chunks
        path,
        media_type=info.media_type,
        filename=info.name,  # sent as an attachment
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )


@router.delete("/{filename}", response_model=FileDeleteResponse)
async def delete_file(filename: str, service: FileServiceDep) -> FileDeleteResponse:
    await service.delete(filename)
    return FileDeleteResponse(name=filename)
