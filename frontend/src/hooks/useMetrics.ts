"use client";

import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { Snapshot } from "@/types/api";

const MAX_SAMPLES = 450; // 15 minutes at one sample every 2 seconds

/** Loads the history once, then polls. Pauses while the tab is hidden. */
export function useMetrics(onExpired: () => void) {
  const [samples, setSamples] = useState<Snapshot[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let timer: number | undefined;
    let interval = 2;
    let run = 0; // invalidates an older loop after the tab was hidden

    const poll = async (id: number, withHistory: boolean) => {
      try {
        if (withHistory) {
          const history = await api.metricsHistory();
          if (id !== run) return;
          interval = history.interval_seconds;
          setSamples(history.samples.slice(-MAX_SAMPLES));
        } else {
          const snapshot = await api.metrics();
          if (id !== run) return;
          setSamples((old) =>
            old.at(-1)?.timestamp === snapshot.timestamp
              ? old
              : [...old, snapshot].slice(-MAX_SAMPLES),
          );
        }
        setError(null);
        withHistory = false;
      } catch (caught) {
        if (id !== run) return;
        const problem = caught as ApiError;
        if (problem.status === 401) return onExpired();
        setError(problem.message);
      }
      timer = window.setTimeout(() => poll(id, withHistory), interval * 1000);
    };

    const restart = () => {
      run += 1;
      window.clearTimeout(timer);
      if (!document.hidden) void poll(run, true);
    };

    restart();
    document.addEventListener("visibilitychange", restart);
    return () => {
      run += 1;
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", restart);
    };
  }, [onExpired]);

  return { samples, latest: samples.at(-1) ?? null, error };
}
