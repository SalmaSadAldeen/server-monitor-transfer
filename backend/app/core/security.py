"""Password hashing (Argon2id), JWT handling and authentication helpers."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Request, Response

from app.core.config import settings
from app.core.errors import AuthenticationError

JWT_ALGORITHM = "HS256"  # fixed on purpose: never taken from the token
ADMIN_SUBJECT = "admin"

# OWASP minimum for Argon2id (19 MiB, 2 passes, 1 lane), suited to a small server.
_password_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """CPU-bound: call from a sync route or a worker thread."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def authenticate_admin(password: str) -> bool:
    stored = settings.admin_password_hash
    if stored is None:
        return False
    return verify_password(password, stored.get_secret_value())


def create_access_token(
    subject: str = ADMIN_SUBJECT, expires_delta: timedelta | None = None
) -> str:
    now = datetime.now(UTC)
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "iat": now, "exp": now + expires_delta}
    return jwt.encode(
        payload, settings.secret_key.get_secret_value(), algorithm=JWT_ALGORITHM
    )


def decode_access_token(token: str) -> str:
    """Return the token subject, or raise AuthenticationError."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid or expired session.") from exc
    if payload["sub"] != ADMIN_SUBJECT:
        raise AuthenticationError("Invalid or expired session.")
    return payload["sub"]


def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        max_age=settings.access_token_expire_minutes * 60,
        path=settings.api_prefix,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path=settings.api_prefix,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def authenticate_request(request: Request) -> str:
    """Validate the session cookie and return the authenticated subject."""
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise AuthenticationError()
    return decode_access_token(token)
