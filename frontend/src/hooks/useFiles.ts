"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { FileList } from "@/types/api";

export function useFiles(onExpired: () => void) {
  const [data, setData] = useState<FileList | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fail = useCallback(
    (caught: unknown) => {
      const problem = caught as ApiError;
      if (problem.status === 401) onExpired();
      else setError(problem.message);
    },
    [onExpired],
  );

  const refresh = useCallback(async () => {
    try {
      setData(await api.listFiles());
      setError(null);
    } catch (caught) {
      fail(caught);
    }
  }, [fail]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const remove = useCallback(
    async (name: string) => {
      try {
        await api.deleteFile(name);
        await refresh();
      } catch (caught) {
        fail(caught);
      }
    },
    [fail, refresh],
  );

  return { data, error, refresh, remove };
}
