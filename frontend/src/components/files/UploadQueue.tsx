import type { UploadItem } from "@/hooks/useUpload";
import { formatBytes } from "@/lib/format";

interface Props {
  items: UploadItem[];
  onDismiss: (id: number) => void;
}

export function UploadQueue({ items, onDismiss }: Props) {
  if (items.length === 0) return null;

  return (
    <ul className="uploads" aria-live="polite">
      {items.map((item) => {
        const percent = item.file.size ? Math.round((item.sent / item.file.size) * 100) : 100;
        const busy = item.state === "uploading" || item.state === "waiting";
        return (
          <li key={item.id} className={item.state}>
            <span className="file-name">
              <bdi>{item.file.name}</bdi>
            </span>
            <span className="note">
              {item.state === "failed" && item.error}
              {item.state === "done" && `Uploaded, ${formatBytes(item.file.size)}`}
              {item.state === "waiting" && "Waiting"}
              {item.state === "uploading" &&
                (percent >= 100 ? "Saving on the server" : `${percent}%`)}
            </span>
            <button className="button quiet" onClick={() => onDismiss(item.id)}>
              {busy ? "Cancel" : "Clear"}
            </button>
            {busy && <progress max={100} value={percent} aria-label={item.file.name} />}
          </li>
        );
      })}
    </ul>
  );
}
