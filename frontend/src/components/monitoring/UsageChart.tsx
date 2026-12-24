"use client";

import "@/lib/chart";
import { Line } from "react-chartjs-2";
import { useChartColors } from "@/hooks/useTheme";
import { formatTime } from "@/lib/format";
import type { Snapshot } from "@/types/api";

interface Series {
  label: string;
  color: string;
  value: (sample: Snapshot) => number | null;
}

interface Props {
  title: string;
  headline: string;
  detail: string;
  samples: Snapshot[];
  series: Series[];
}

export function UsageChart({ title, headline, detail, samples, series }: Props) {
  const colors = useChartColors();
  const visible = series.filter((s) => samples.some((sample) => s.value(sample) != null));

  return (
    <section className="panel">
      <h2>{title}</h2>
      <p className="headline">{headline}</p>
      <p className="note">{detail}</p>
      <div className="usage-chart">
        <Line
          role="img"
          aria-label={`${title} history, in percent`}
          data={{
            labels: samples.map((s) => formatTime(s.timestamp)),
            datasets: visible.map((s) => ({
              label: s.label,
              data: samples.map(s.value),
              borderColor: s.color,
              backgroundColor: `${s.color}1f`,
              borderWidth: 2,
              fill: true,
              pointRadius: 0,
              cubicInterpolationMode: "monotone" as const,
            })),
          }}
          options={{
            animation: false,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
              tooltip: {
                callbacks: {
                  label: (item) => `${item.dataset.label}: ${(item.parsed.y ?? 0).toFixed(1)}%`,
                },
              },
            },
            scales: {
              x: { display: false },
              y: {
                min: 0,
                suggestedMax: 100,
                border: { display: false },
                grid: { color: colors.grid },
                ticks: { color: colors.text, stepSize: 25, callback: (value) => `${value}%` },
              },
            },
          }}
        />
      </div>
      {visible.length > 1 && (
        <ul className="legend">
          {visible.map((s) => (
            <li key={s.label} style={{ "--swatch": s.color } as React.CSSProperties}>
              {s.label}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
