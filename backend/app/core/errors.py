"""Application exceptions and handlers producing one JSON error shape.

{"error": {"code": "...", "message": "...", "details": ... | null}}
"""

import errno
import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class. Messages are sent to clients, so keep internals out of them."""

    status_code = 400
    code = "application_error"
    message = "The request could not be completed."
    headers: Mapping[str, str] | None = None

    def __init__(self, message: str | None = None, details: Any = None) -> None:
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class AuthenticationError(AppError):
    status_code = 401
    code = "authentication_failed"
    message = "Authentication is required."
    headers = {"WWW-Authenticate": "Bearer"}


class AuthorizationError(AppError):
    status_code = 403
    code = "forbidden"
    message = "You are not allowed to perform this action."


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "The requested resource was not found."


class FileOperationError(AppError):
    status_code = 500
    code = "file_error"
    message = "The file operation failed."


class InvalidFilenameError(FileOperationError):
    status_code = 400
    code = "invalid_filename"
    message = "The filename is not allowed."


class FileConflictError(FileOperationError):
    status_code = 409
    code = "file_exists"
    message = "A file with this name already exists."


class FileTooLargeError(FileOperationError):
    status_code = 413
    code = "file_too_large"
    message = "The file exceeds the maximum upload size."


class InsufficientStorageError(FileOperationError):
    status_code = 507
    code = "insufficient_storage"
    message = "There is not enough storage space."


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
        headers=headers,
    )


async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error("%s on %s", exc.code, request.url.path, exc_info=exc)
    return error_response(
        exc.status_code, exc.code, exc.message, exc.details, exc.headers
    )


async def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Never echo the submitted input: it may contain a password.
    details = [
        {"location": [str(part) for part in e["loc"]], "message": e["msg"]}
        for e in exc.errors()
    ]
    return error_response(422, "validation_error", "Invalid request.", details)


async def handle_http_error(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    codes = {401: "authentication_failed", 403: "forbidden", 404: "not_found"}
    return error_response(
        exc.status_code,
        codes.get(exc.status_code, "http_error"),
        str(exc.detail),
        headers=exc.headers,
    )


async def handle_os_error(request: Request, exc: OSError) -> JSONResponse:
    logger.error("File system error on %s", request.url.path, exc_info=exc)
    if exc.errno in (errno.ENOSPC, errno.EDQUOT):
        error: AppError = InsufficientStorageError()
    else:
        error = FileOperationError()
    return error_response(error.status_code, error.code, error.message)


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error on %s", request.url.path, exc_info=exc)
    details = None if settings.is_production else {"type": type(exc).__name__}
    return error_response(500, "internal_error", "Internal server error.", details)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(OSError, handle_os_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
