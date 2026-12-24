"""Login, current user and logout for the single user."""

import threading
import time

from fastapi import APIRouter, Request, Response

from app.api.deps import CurrentUserDep, SettingsDep
from app.core.errors import AppError, AuthenticationError
from app.core.security import (
    ADMIN_SUBJECT,
    authenticate_admin,
    clear_auth_cookie,
    create_access_token,
    set_auth_cookie,
)
from app.schemas.auth import CurrentUser, LoginRequest, LoginResponse, LogoutResponse

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_ATTEMPTS = 5
WINDOW_SECONDS = 300
MAX_TRACKED_CLIENTS = 1000

_attempts: dict[str, list[float]] = {}
_attempts_lock = threading.Lock()
# Argon2 is memory and CPU heavy: limit how many run at the same time
_hashing_slots = threading.BoundedSemaphore(2)


class TooManyAttemptsError(AppError):
    status_code = 429
    code = "too_many_attempts"
    message = "Too many login attempts. Try again later."
    headers = {"Retry-After": str(WINDOW_SECONDS)}


def _register_attempt(client: str) -> None:
    """Count the attempt before checking it, so parallel requests cannot bypass."""
    now = time.monotonic()
    with _attempts_lock:
        recent = [t for t in _attempts.get(client, []) if now - t < WINDOW_SECONDS]
        if len(recent) >= MAX_ATTEMPTS:
            raise TooManyAttemptsError()
        if client not in _attempts and len(_attempts) >= MAX_TRACKED_CLIENTS:
            _attempts.pop(next(iter(_attempts)))
        _attempts[client] = [*recent, now]


@router.post("/login", response_model=LoginResponse)
def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> LoginResponse:
    # A sync route: FastAPI runs it in a worker thread, off the event loop
    client = request.client.host if request.client else "unknown"
    _register_attempt(client)

    with _hashing_slots:
        valid = authenticate_admin(credentials.password.get_secret_value())
    if not valid:
        raise AuthenticationError("Invalid password.")

    with _attempts_lock:
        _attempts.pop(client, None)
    set_auth_cookie(response, create_access_token())
    return LoginResponse(
        user=CurrentUser(username=ADMIN_SUBJECT),
        expires_in_seconds=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=CurrentUser)
def me(user: CurrentUserDep) -> CurrentUser:
    return user


@router.post("/logout", response_model=LogoutResponse)
def logout(response: Response) -> LogoutResponse:
    """Remove the cookie. JWTs are stateless, so a copied token lasts until expiry."""
    clear_auth_cookie(response)
    return LogoutResponse()
