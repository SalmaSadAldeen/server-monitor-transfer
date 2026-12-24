"""Reusable FastAPI dependencies."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.security import authenticate_request
from app.schemas.auth import CurrentUser
from app.services.file_service import FileService

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_current_user(request: Request) -> CurrentUser:
    """Require a valid session cookie; raises AuthenticationError (401)."""
    return CurrentUser(username=authenticate_request(request))


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


@lru_cache
def get_file_service() -> FileService:
    """One shared instance, so the upload concurrency limit applies globally."""
    settings = get_settings()
    return FileService(
        upload_dir=settings.upload_dir,
        tmp_dir=settings.upload_tmp_dir,
        max_upload_size=settings.max_upload_size_bytes,
    )


FileServiceDep = Annotated[FileService, Depends(get_file_service)]
