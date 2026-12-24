"""Authentication request and response schemas (single user)."""

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: SecretStr = Field(min_length=1, max_length=128)


class CurrentUser(BaseModel):
    username: str


class LoginResponse(BaseModel):
    """The token itself travels only in the HttpOnly cookie, never in the body."""

    user: CurrentUser
    expires_in_seconds: int = Field(gt=0)


class LogoutResponse(BaseModel):
    message: str = "Logged out."
