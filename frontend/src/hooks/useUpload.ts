"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, uploadFile } from "@/lib/api";
import { formatBytes } from "@/lib/format";
import type { FileList } from "@/types/api";

export interface UploadItem {
  id: number;
  file: File;
  sent: number;
  state: "waiting" | "uploading" | "done" | "failed";
  error?: string;
}

/** Uploads one file at a time, which is gentle on a single-CPU server. */
export function useUpload(
  list: FileList | null,
  onUploaded: () => void,
  onExpired: () => void,
) {
  const [items, setItems] = useState<UploadItem[]>([]);
  const nextId = useRef(0);
  const active = useRef<{ id: number; abort: () => void } | null>(null);

  const update = useCallback((id: number, patch: Partial<UploadItem>) => {
    setItems((old) => old.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  }, []);

  const add = useCallback(
    (files: File[]) => {
      const added = files.map((file): UploadItem => {
        const item: UploadItem = { id: nextId.current++, file, sent: 0, state: "waiting" };
        // Catch obvious problems before sending any bytes
        if (list && file.size > list.max_upload_size_bytes) {
          item.state = "failed";
          item.error = `Larger than the ${formatBytes(list.max_upload_size_bytes)} limit.`;
        } else if (list?.files.some((existing) => existing.name === file.name)) {
          item.state = "failed";
          item.error = "A file with this name already exists.";
        }
        return item;
      });
      setItems((old) => [...old, ...added]);
    },
    [list],
  );

  useEffect(() => {
    if (active.current) return;
    const next = items.find((item) => item.state === "waiting");
    if (!next) return;

    const upload = uploadFile(next.file, (sent) => update(next.id, { sent }));
    active.current = { id: next.id, abort: upload.abort };
    update(next.id, { state: "uploading" });
    upload.done.then(
      () => {
        active.current = null;
        update(next.id, { state: "done", sent: next.file.size });
        onUploaded();
      },
      (error: ApiError) => {
        active.current = null;
        if (error.status === 401) onExpired();
        update(next.id, { state: "failed", error: error.message });
      },
    );
  }, [items, update, onUploaded, onExpired]);

  const dismiss = useCallback((id: number) => {
    if (active.current?.id === id) active.current.abort();
    setItems((old) => old.filter((item) => item.id !== id));
  }, []);

  // Abort if the dashboard is closed
  useEffect(() => () => active.current?.abort(), []);

  return { items, add, dismiss };
}
