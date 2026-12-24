"use client";

import { useState } from "react";
import { useFiles } from "@/hooks/useFiles";
import { useUpload } from "@/hooks/useUpload";
import { formatBytes } from "@/lib/format";
import { DropZone } from "./DropZone";
import { FileTable } from "./FileTable";
import { UploadQueue } from "./UploadQueue";

export function FilesSection({ onExpired }: { onExpired: () => void }) {
  const { data, error, refresh, remove } = useFiles(onExpired);
  const uploads = useUpload(data, refresh, onExpired);
  const [query, setQuery] = useState("");

  const shown =
    data?.files.filter((f) => f.name.toLowerCase().includes(query.trim().toLowerCase())) ?? [];

  return (
    <section className="panel files" aria-labelledby="files-title">
      <div className="files-head">
        <div>
          <h2 id="files-title">Files</h2>
          <p className="note">
            {data
              ? `${data.total_count} ${data.total_count === 1 ? "file" : "files"}, ${formatBytes(data.total_size_bytes)}`
              : "Loading"}
          </p>
        </div>
        <input
          type="search"
          placeholder="Search by name"
          aria-label="Search files by name"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <button className="button quiet" onClick={() => void refresh()}>
          Refresh
        </button>
      </div>

      <DropZone maxBytes={data?.max_upload_size_bytes} onFiles={uploads.add} />
      <UploadQueue items={uploads.items} onDismiss={uploads.dismiss} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {shown.length > 0 && <FileTable files={shown} onDelete={remove} />}
      {data && shown.length === 0 && (
        <p className="empty">
          {data.total_count === 0
            ? "No files yet. Drop one above to send it to the server."
            : "No file name matches your search."}
        </p>
      )}
    </section>
  );
}
