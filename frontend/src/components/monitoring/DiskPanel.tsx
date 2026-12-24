"use client";

import "@/lib/chart";
import { Doughnut } from "react-chartjs-2";
import { useChartColors } from "@/hooks/useTheme";
import { formatBytes } from "@/lib/format";
import type { Snapshot } from "@/types/api";

export function DiskPanel({ disk }: { disk: Snapshot["disk"] }) {
  const colors = useChartColors();
  const almostFull = (disk?.percent ?? 0) >= 90;

  return (
    <section className="panel">
      <h2>Disk</h2>
      <p className="headline">{disk ? `${formatBytes(disk.free_bytes)} free` : "—"}</p>
      <p className="note">
        {disk
          ? `${formatBytes(disk.used_bytes)} of ${formatBytes(disk.total_bytes)} used`
          : "Not available on this server"}
      </p>
      <div className="disk-chart">
        <Doughnut
          role="img"
          aria-label={`Disk ${disk?.percent ?? 0} percent used`}
          data={{
            labels: ["Used", "Free"],
            datasets: [
              {
                data: disk ? [disk.used_bytes, disk.free_bytes] : [0, 1],
                backgroundColor: [almostFull ? colors.outgoing : colors.account, colors.track],
                borderWidth: 0,
              },
            ],
          }}
          options={{
            animation: false,
            maintainAspectRatio: false,
            cutout: "82%",
            plugins: {
              tooltip: { callbacks: { label: (item) => formatBytes(item.parsed) } },
            },
          }}
        />
        <strong>{disk ? `${Math.round(disk.percent)}%` : ""}</strong>
      </div>
    </section>
  );
}
