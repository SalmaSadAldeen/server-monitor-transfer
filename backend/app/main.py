"""FastAPI application factory. The server is started from the command line."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, files, health, monitoring
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.services.monitoring_service import MonitoringService

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def prepare_storage(settings: Settings) -> None:
    """Create the directories and remove partial uploads left by a crash.

    Safe only because the application runs as a single worker process.
    """
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_tmp_dir.mkdir(parents=True, exist_ok=True)
    for leftover in settings.upload_tmp_dir.glob("*.part"):
        leftover.unlink(missing_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    prepare_storage(settings)
    monitoring_service = MonitoringService(
        disk_path=settings.upload_dir,
        interval_seconds=settings.monitoring_interval_seconds,
        history_seconds=settings.monitoring_history_seconds,
    )
    await monitoring_service.start()
    app.state.monitoring = monitoring_service
    logger.info("Application started (%s)", settings.environment)
    try:
        yield
    finally:
        await monitoring_service.stop()
        logger.info("Application stopped")


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    prefix = settings.api_prefix
    show_docs = not settings.is_production

    app = FastAPI(
        title=settings.app_name,
        description="Private file transfer and server monitoring API.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=f"{prefix}/docs" if show_docs else None,
        redoc_url=None,
        openapi_url=f"{prefix}/openapi.json" if show_docs else None,
    )

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type"],
        )

    register_exception_handlers(app)
    for router in (auth.router, files.router, monitoring.router):
        app.include_router(router, prefix=prefix)
    app.include_router(health.router)  # /health and /ready, without the prefix
    return app


app = create_app()
