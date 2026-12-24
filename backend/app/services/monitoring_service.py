"""Periodic sampling of server metrics with a small in-memory history.

One background task samples at a fixed interval, so the cost does not grow with
the number of clients: endpoints only read the cached result.
"""

import asyncio
import logging
import os
import time
from collections import deque
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

import psutil
from pydantic import BaseModel


from app.schemas.monitoring import (
    CgroupMetrics,
    CpuMetrics,
    DiskMetrics,
    MemoryMetrics,
    NetworkMetrics,
    SystemMetrics,
)

logger = logging.getLogger(__name__)

CGROUP_ROOT = Path("/sys/fs/cgroup")
FIRST_SAMPLE_DELAY = 0.5


class SystemSnapshot(SystemMetrics):
    """SystemMetrics plus uptime; any section may be None when unavailable."""

    cpu: CpuMetrics | None = None
    memory: MemoryMetrics | None = None
    disk: DiskMetrics | None = None
    network: NetworkMetrics | None = None
    uptime_seconds: float | None = None


class SnapshotHistory(BaseModel):
    interval_seconds: float
    samples: list[SystemSnapshot]


def _safe[T](name: str, collect: Callable[[], T]) -> T | None:
    try:
        return collect()
    except Exception:  # one failing metric must not break the others
        logger.debug("Metric %s is unavailable", name, exc_info=True)
        return None


def _read(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _cgroup_dirs() -> list[Path]:
    """Our cgroup v2 directory and its parents; empty if not available."""
    content = _read(Path("/proc/self/cgroup"))
    for line in (content or "").splitlines():
        if line.startswith("0::"):
            leaf = CGROUP_ROOT / line[3:].lstrip("/")
            dirs = [leaf, *leaf.parents]
            return [d for d in dirs if d.is_relative_to(CGROUP_ROOT) and d.is_dir()]
    return []


class MonitoringService:
    def __init__(
        self, disk_path: Path, interval_seconds: float, history_seconds: int
    ) -> None:
        self.disk_path = disk_path
        self.interval_seconds = interval_seconds
        size = max(1, int(history_seconds / interval_seconds))
        self._history: deque[SystemSnapshot] = deque(maxlen=size)
        self._task: asyncio.Task[None] | None = None
        self._previous_network: tuple[float, int, int] | None = None
        self._previous_cpu_usage: tuple[float, Path, int] | None = None

    # ----- lifecycle -----

    async def start(self) -> None:
        _safe("cpu", lambda: psutil.cpu_percent(interval=None))  # set baseline
        _safe("cgroup", self._cgroup)
        _safe("network", self._network)
        await asyncio.sleep(FIRST_SAMPLE_DELAY)
        await self._sample()
        self._task = asyncio.create_task(self._run(), name="metrics-sampler")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    # ----- reading -----

    def current(self) -> SystemSnapshot | None:
        return self._history[-1] if self._history else None

    def history(self) -> SnapshotHistory:
        return SnapshotHistory(
            interval_seconds=self.interval_seconds, samples=list(self._history)
        )

    # ----- sampling -----

    async def _run(self) -> None:
        while True:
            await asyncio.sleep(self.interval_seconds)
            try:
                await self._sample()
            except Exception:
                logger.exception("Metrics sampling failed")

    async def _sample(self) -> None:
        self._history.append(await asyncio.to_thread(self._collect))

    def _collect(self) -> SystemSnapshot:
        return SystemSnapshot(
            timestamp=datetime.now(UTC),
            cpu=_safe("cpu", self._cpu),
            memory=_safe("memory", self._memory),
            disk=_safe("disk", self._disk),
            network=_safe("network", self._network),
            cgroup=_safe("cgroup", self._cgroup),
            uptime_seconds=_safe(
                "uptime", lambda: max(0.0, time.time() - psutil.boot_time())
            ),
        )

    def _cpu(self) -> CpuMetrics:
        return CpuMetrics(
            percent=psutil.cpu_percent(interval=None),
            logical_count=psutil.cpu_count() or 1,
        )

    def _memory(self) -> MemoryMetrics:
        memory = psutil.virtual_memory()
        return MemoryMetrics(
            total_bytes=memory.total,
            used_bytes=memory.total - memory.available,
            available_bytes=memory.available,
            percent=memory.percent,
        )

    def _disk(self) -> DiskMetrics:
        usage = psutil.disk_usage(str(self.disk_path))
        return DiskMetrics(
            total_bytes=usage.total,
            used_bytes=usage.used,
            free_bytes=usage.free,
            percent=usage.percent,
        )

    def _network(self) -> NetworkMetrics:
        counters = [
            value
            for name, value in psutil.net_io_counters(pernic=True).items()
            if name != "lo" and not name.startswith("Loopback")
        ]
        sent = sum(c.bytes_sent for c in counters)
        received = sum(c.bytes_recv for c in counters)
        now = time.monotonic()

        send_rate = receive_rate = None
        if self._previous_network is not None:
            then, old_sent, old_received = self._previous_network
            elapsed = now - then
            # A negative difference means a counter reset: skip that rate
            if elapsed > 0 and sent >= old_sent:
                send_rate = (sent - old_sent) / elapsed
            if elapsed > 0 and received >= old_received:
                receive_rate = (received - old_received) / elapsed
        self._previous_network = (now, sent, received)

        return NetworkMetrics(
            bytes_sent=sent,
            bytes_received=received,
            send_rate=send_rate,
            receive_rate=receive_rate,
        )

    def _cgroup(self) -> CgroupMetrics | None:
        dirs = _cgroup_dirs()
        if not dirs:
            return None

        # The tightest limit may be set on any parent group
        cpu_limit: float | None = None
        memory_limit: int | None = None
        cpu_dir = memory_dir = dirs[0]
        for directory in dirs:
            quota = (_read(directory / "cpu.max") or "max").split()
            if quota[0] != "max":
                cores = int(quota[0]) / int(quota[1])
                if cpu_limit is None or cores < cpu_limit:
                    cpu_limit, cpu_dir = cores, directory
            limit = _read(directory / "memory.max")
            if (
                limit
                and limit != "max"
                and (memory_limit is None or int(limit) < memory_limit)
            ):
                memory_limit, memory_dir = int(limit), directory

        # CPU pinning (affinity / cpuset) is also a limit
        logical = psutil.cpu_count() or 1
        allowed = len(os.sched_getaffinity(0))
        if allowed < logical and (cpu_limit is None or allowed < cpu_limit):
            cpu_limit = float(allowed)

        used = _read(memory_dir / "memory.current")
        return CgroupMetrics(
            cpu_limit_cores=cpu_limit,
            cpu_percent=self._cgroup_cpu_percent(cpu_dir, cpu_limit or logical),
            memory_limit_bytes=memory_limit,
            memory_used_bytes=int(used) if used else None,
        )

    def _cgroup_cpu_percent(self, directory: Path, cores: float) -> float | None:
        """Usage since the previous sample, relative to the cores we may use."""
        stats = dict(
            line.split() for line in (_read(directory / "cpu.stat") or "").splitlines()
        )
        if "usage_usec" not in stats:
            return None
        usage, now = int(stats["usage_usec"]), time.monotonic()
        previous, self._previous_cpu_usage = (
            self._previous_cpu_usage,
            (now, directory, usage),
        )
        if previous is None or previous[1] != directory:
            return None
        elapsed = now - previous[0]
        if elapsed <= 0 or usage < previous[2]:
            return None
        return (usage - previous[2]) / 1_000_000 / elapsed / cores * 100
