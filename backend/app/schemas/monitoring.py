"""System monitoring response schemas. Sizes are bytes, rates are bytes/second."""

from pydantic import AwareDatetime, BaseModel, Field


class CpuMetrics(BaseModel):
    percent: float = Field(ge=0, le=100)
    logical_count: int = Field(ge=1)


class MemoryMetrics(BaseModel):
    total_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    available_bytes: int = Field(ge=0)
    percent: float = Field(ge=0, le=100)


class DiskMetrics(BaseModel):
    total_bytes: int = Field(ge=0)
    used_bytes: int = Field(ge=0)
    free_bytes: int = Field(ge=0)
    percent: float = Field(ge=0, le=100)


class NetworkMetrics(BaseModel):
    bytes_sent: int = Field(ge=0)
    bytes_received: int = Field(ge=0)
    # None until two samples exist
    send_rate: float | None = Field(default=None, ge=0)
    receive_rate: float | None = Field(default=None, ge=0)


class CgroupMetrics(BaseModel):
    """Limits of our own process group. None means unavailable or unlimited."""

    cpu_limit_cores: float | None = Field(default=None, gt=0)
    cpu_percent: float | None = Field(default=None, ge=0)
    memory_limit_bytes: int | None = Field(default=None, ge=0)
    memory_used_bytes: int | None = Field(default=None, ge=0)


class SystemMetrics(BaseModel):
    timestamp: AwareDatetime
    cpu: CpuMetrics
    memory: MemoryMetrics
    disk: DiskMetrics
    network: NetworkMetrics
    cgroup: CgroupMetrics | None = None


class MetricsHistoryResponse(BaseModel):
    interval_seconds: float = Field(gt=0)
    samples: list[SystemMetrics]
