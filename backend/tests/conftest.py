"""Test setup: a temporary storage folder and throwaway credentials.

Environment variables are set before the app is imported and override .env,
so tests never touch your real files or password.
"""

import os
import secrets
import tempfile
from pathlib import Path

import pytest
from argon2 import PasswordHasher

PASSWORD = "test-password"
DATA_DIR = Path(tempfile.mkdtemp(prefix="smt-tests-"))

os.environ.update(
    SECRET_KEY=secrets.token_urlsafe(48),
    ADMIN_PASSWORD_HASH=PasswordHasher().hash(PASSWORD),
    ENVIRONMENT="development",
    UPLOAD_DIR=str(DATA_DIR / "files"),
    MAX_UPLOAD_SIZE_BYTES="1000",
    COOKIE_SECURE="false",
    CORS_ORIGINS="",
    API_PREFIX="/api",
)

from fastapi.testclient import TestClient  # noqa: E402

from app.api.routes import auth  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    auth._attempts.clear()
    for path in (DATA_DIR / "files").glob("*"):
        path.unlink()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def logged_in(client):
    response = client.post("/api/auth/login", json={"password": PASSWORD})
    assert response.status_code == 200
    return client
