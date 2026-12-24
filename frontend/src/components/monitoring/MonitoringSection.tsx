"use client";

import { useChartColors } from "@/hooks/useTheme";
import { formatBytes } from "@/lib/format";
import type { Snapshot } from "@/types/api";
import { DiskPanel } from "./DiskPanel";
import { TrafficPanel } from "./TrafficPanel";
import { UsageChart } from "./UsageChart";

export function MonitoringSection({ samples }: { samples: Snapshot[] }) {
  const colors = useChartColors();
  const latest = samples.at(-1);
  const group = latest?.cgroup;
  const memory = latest?.memory;

  const accountMemory = (s: Snapshot) => {
    const used = s.cgroup?.memory_used_bytes;
    const limit = s.cgroup?.memory_limit_bytes;
    return used != null && limit ? (used / limit) * 100 : null;
  };

  const cpuDetail = group?.cpu_limit_cores
    ? `Your account may use ${group.cpu_limit_cores} CPU`
    : latest?.cpu
      ? `Whole server, ${latest.cpu.logical_count} logical CPUs`
      : "Waiting for data";

  const memoryDetail =
    group?.memory_limit_bytes && group.memory_used_bytes != null
      ? `Account: ${formatBytes(group.memory_used_bytes)} of ${formatBytes(group.memory_limit_bytes)}`
      : memory
        ? `${formatBytes(memory.used_bytes)} of ${formatBytes(memory.total_bytes)} on the server`
        : "Waiting for data";

  return (
    <>
      <TrafficPanel samples={samples} />
      <div className="vitals">
        <UsageChart
          title="Processor"
          headline={latest?.cpu ? `${latest.cpu.percent.toFixed(0)}%` : "—"}
          detail={cpuDetail}
          samples={samples}
          series={[
            { label: "Server", color: colors.incoming, value: (s) => s.cpu?.percent ?? null },
            { label: "Your account", color: colors.account, value: (s) => s.cgroup?.cpu_percent ?? null },
          ]}
        />
        <UsageChart
          title="Memory"
          headline={memory ? `${memory.percent.toFixed(0)}%` : "—"}
          detail={memoryDetail}
          samples={samples}
          series={[
            { label: "Server", color: colors.incoming, value: (s) => s.memory?.percent ?? null },
            { label: "Your account", color: colors.account, value: accountMemory },
          ]}
        />
        <DiskPanel disk={latest?.disk ?? null} />
      </div>
    </>
  );
}
