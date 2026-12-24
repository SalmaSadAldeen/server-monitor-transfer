"""Public liveness and readiness checks. They reveal no system details."""

import os

from fastapi import APIRouter, Response, status

from app.api.deps import SettingsDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(response: Response, settings: SettingsDep) -> dict[str, str]:
    """Ready when both storage directories exist and are writable."""
    writable = all(
        path.is_dir() and os.access(path, os.W_OK | os.X_OK)
        for path in (settings.upload_dir, settings.upload_tmp_dir)
    )
    if not writable:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready"}
    return {"status": "ready"}
