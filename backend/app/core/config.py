"""Typed application settings loaded from the environment and backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings. Real environment variables override .env values."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Server Monitor Transfer"
    environment: Literal["development", "production"] = "production"
    api_prefix: str = "/api"

    # Authentication (no defaults for secrets)
    secret_key: SecretStr = Field(min_length=32)
    admin_password_hash: SecretStr | None = None
    access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)
    auth_cookie_name: str = "access_token"
    cookie_secure: bool = True

    # CORS: comma-separated in the environment, only needed in development
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # Files
    upload_dir: Path = Path.home() / "server-monitor-data" / "files"
    max_upload_size_bytes: int = Field(default=1024**3, gt=0)

    # Monitoring
    monitoring_interval_seconds: float = Field(default=2.0, ge=1.0, le=60.0)
    monitoring_history_seconds: int = Field(default=900, ge=60, le=3600)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def upload_tmp_dir(self) -> Path:
        """Partial uploads live next to upload_dir so the final move is atomic."""
        return self.upload_dir.parent / "tmp"

    @field_validator("api_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        return "/" + value.strip("/")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [o.strip().rstrip("/") for o in value.split(",") if o.strip()]
        return value

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard_origin(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("'*' is not allowed because requests carry cookies")
        return value

    @field_validator("upload_dir")
    @classmethod
    def validate_upload_dir(cls, value: Path) -> Path:
        path = value.expanduser()
        if not path.is_absolute():
            raise ValueError("UPLOAD_DIR must be an absolute path")
        path = path.resolve()
        if path.is_relative_to(BACKEND_DIR):
            raise ValueError("UPLOAD_DIR must be outside the source code directory")
        return path

    @model_validator(mode="after")
    def require_password_in_production(self) -> Self:
        if self.is_production and self.admin_password_hash is None:
            raise ValueError("ADMIN_PASSWORD_HASH is required in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return the single, cached Settings instance."""
    return Settings()


settings = get_settings()
