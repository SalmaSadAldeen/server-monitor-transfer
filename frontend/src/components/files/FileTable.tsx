"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/format";
import type { FileInfo } from "@/types/api";

type SortKey = "name" | "size_bytes" | "modified_at";

interface Props {
  files: FileInfo[];
  onDelete: (name: string) => Promise<void>;
}

const COLUMNS: { key: SortKey; label: string }[] = [
  { key: "name", label: "Name" },
  { key: "size_bytes", label: "Size" },
  { key: "modified_at", label: "Modified" },
];

export function FileTable({ files, onDelete }: Props) {
  const [sort, setSort] = useState<{ key: SortKey; down: boolean }>({
    key: "modified_at",
    down: true,
  });
  const [confirming, setConfirming] = useState<string | null>(null);

  const sorted = [...files].sort((a, b) => {
    const result =
      sort.key === "size_bytes"
        ? a.size_bytes - b.size_bytes
        : a[sort.key].localeCompare(b[sort.key]);
    return sort.down ? -result : result;
  });

  return (
    <table className="file-table">
      <thead>
        <tr>
          {COLUMNS.map(({ key, label }) => (
            <th
              key={key}
              aria-sort={sort.key === key ? (sort.down ? "descending" : "ascending") : "none"}
            >
              <button onClick={() => setSort({ key, down: sort.key === key && !sort.down })}>
                {label}
                {sort.key === key && <span aria-hidden="true">{sort.down ? " ▾" : " ▴"}</span>}
              </button>
            </th>
          ))}
          <th aria-label="Actions" />
        </tr>
      </thead>
      <tbody>
        {sorted.map((file) => (
          <tr key={file.name}>
            <td>
              <bdi className="file-name">{file.name}</bdi>
            </td>
            <td>{formatBytes(file.size_bytes)}</td>
            <td>{formatDate(file.modified_at)}</td>
            <td className="actions">
              {confirming === file.name ? (
                <>
                  <button
                    className="button danger"
                    onClick={() => {
                      setConfirming(null);
                      void onDelete(file.name);
                    }}
                  >
                    Delete for good
                  </button>
                  <button className="button quiet" onClick={() => setConfirming(null)}>
                    Keep
                  </button>
                </>
              ) : (
                <>
                  <a className="button" href={api.downloadUrl(file.name)} download>
                    Download
                  </a>
                  <button className="button quiet" onClick={() => setConfirming(file.name)}>
                    Delete
                  </button>
                </>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
