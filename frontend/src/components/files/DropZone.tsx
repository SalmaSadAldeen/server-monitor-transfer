"use client";

import { useEffect, useRef, useState } from "react";
import { formatBytes } from "@/lib/format";

interface Props {
  maxBytes: number | undefined;
  onFiles: (files: File[]) => void;
}

export function DropZone({ maxBytes, onFiles }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  // A file dropped outside the zone must not replace the dashboard
  useEffect(() => {
    const block = (event: DragEvent) => event.preventDefault();
    window.addEventListener("dragover", block);
    window.addEventListener("drop", block);
    return () => {
      window.removeEventListener("dragover", block);
      window.removeEventListener("drop", block);
    };
  }, []);

  return (
    <>
      <button
        type="button"
        className={over ? "dropzone over" : "dropzone"}
        onClick={() => input.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          setOver(false);
          onFiles(Array.from(event.dataTransfer.files));
        }}
      >
        <strong>{over ? "Release to upload" : "Drop files here or choose files"}</strong>
        {maxBytes && <span>Up to {formatBytes(maxBytes)} each</span>}
      </button>
      <input
        ref={input}
        type="file"
        multiple
        hidden
        onChange={(event) => {
          onFiles(Array.from(event.target.files ?? []));
          event.target.value = "";
        }}
      />
    </>
  );
}
