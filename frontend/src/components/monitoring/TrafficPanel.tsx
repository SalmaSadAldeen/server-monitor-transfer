"use client";

import "@/lib/chart";
import { Line } from "react-chartjs-2";
import { useChartColors } from "@/hooks/useTheme";
import { formatRate, formatTime } from "@/lib/format";
import type { Snapshot } from "@/types/api";

/** Download is drawn above the zero line and upload below it. */
export function TrafficPanel({ samples }: { samples: Snapshot[] }) {
  const colors = useChartColors();
  const latest = samples.at(-1)?.network;
  // Pad on the left so new data always enters from the right
  const window = 150;
  const recent = samples.slice(-window);
  const padding = Array<null>(window - recent.length).fill(null);

  const series = (label: string, color: string, values: (number | null)[]) => ({
    label,
    data: [...padding, ...values],
    borderColor: color,
    backgroundColor: `${color}33`,
    borderWidth: 2,
    fill: "origin",
    pointRadius: 0,
    tension: 0.35,
    cubicInterpolationMode: "monotone" as const,
  });

  return (
    <section className="panel traffic" aria-labelledby="traffic-title">
      <div className="traffic-readout">
        <h2 id="traffic-title">Network</h2>
        <dl>
          <div className="incoming">
            <dt>↓ Download</dt>
            <dd>{formatRate(latest?.receive_rate)}</dd>
          </div>
          <div className="outgoing">
            <dt>↑ Upload</dt>
            <dd>{formatRate(latest?.send_rate)}</dd>
          </div>
        </dl>
        <p className="note">Whole server, measured from the server&apos;s side.</p>
      </div>
      <div className="traffic-chart">
        <Line
          aria-label="Live network traffic. Download above the line, upload below."
          role="img"
          data={{
            labels: [...padding.map(() => ""), ...recent.map((s) => formatTime(s.timestamp))],
            datasets: [
              series("Download", colors.incoming, recent.map((s) => s.network?.receive_rate ?? null)),
              series(
                "Upload",
                colors.outgoing,
                recent.map((s) => (s.network?.send_rate == null ? null : -s.network.send_rate)),
              ),
            ],
          }}
          options={{
            animation: false,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
              tooltip: {
                callbacks: {
                  label: (item) =>
                    `${item.dataset.label}: ${formatRate(Math.abs(item.parsed.y ?? 0))}`,
                },
              },
            },
            scales: {
              x: { display: false },
              y: {
                position: "right",
                suggestedMin: -10240,
                suggestedMax: 10240,
                border: { display: false },
                grid: { color: (line) => (line.tick.value === 0 ? colors.text : colors.grid) },
                ticks: { color: colors.text, maxTicksLimit: 5, callback: (value) => formatRate(Math.abs(Number(value))) },
              },
            },
          }}
        />
      </div>
    </section>
  );
}
