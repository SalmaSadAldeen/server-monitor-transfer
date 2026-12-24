"""Authenticated monitoring endpoints. They only read cached samples."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.schemas.monitoring import (
    CpuMetrics,
    DiskMetrics,
    MemoryMetrics,
    NetworkMetrics,
)
from app.services.monitoring_service import (
    MonitoringService,
    SnapshotHistory,
    SystemSnapshot,
)

router = APIRouter(
    prefix="/monitoring",
    tags=["monitoring"],
    dependencies=[Depends(get_current_user)],
)


class MetricUnavailableError(AppError):
    status_code = 503
    code = "metric_unavailable"
    message = "This metric is currently unavailable."


def get_monitoring_service(request: Request) -> MonitoringService:
    return request.app.state.monitoring


ServiceDep = Annotated[MonitoringService, Depends(get_monitoring_service)]


def get_snapshot(service: ServiceDep) -> SystemSnapshot:
    snapshot = service.current()
    if snapshot is None:
        raise MetricUnavailableError()
    return snapshot


SnapshotDep = Annotated[SystemSnapshot, Depends(get_snapshot)]


def _require[T](value: T | None) -> T:
    if value is None:
        raise MetricUnavailableError()
    return value


@router.get("", response_model=SystemSnapshot)
async def current_metrics(snapshot: SnapshotDep) -> SystemSnapshot:
    return snapshot


@router.get("/history", response_model=SnapshotHistory)
async def metrics_history(service: ServiceDep) -> SnapshotHistory:
    return service.history()


@router.get("/cpu", response_model=CpuMetrics)
async def cpu(snapshot: SnapshotDep) -> CpuMetrics:
    return _require(snapshot.cpu)


@router.get("/memory", response_model=MemoryMetrics)
async def memory(snapshot: SnapshotDep) -> MemoryMetrics:
    return _require(snapshot.memory)


@router.get("/disk", response_model=DiskMetrics)
async def disk(snapshot: SnapshotDep) -> DiskMetrics:
    return _require(snapshot.disk)


@router.get("/network", response_model=NetworkMetrics)
async def network(snapshot: SnapshotDep) -> NetworkMetrics:
    """Total byte counters and current bandwidth in bytes per second."""
    return _require(snapshot.network)
