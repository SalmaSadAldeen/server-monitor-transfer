import type { CurrentUser, FileInfo, FileList, MetricsHistory, Snapshot } from "@/types/api";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
  }
}

function toApiError(status: number, body: unknown): ApiError {
  const error = (body as { error?: { code?: string; message?: string } } | null)?.error;
  return new ApiError(
    error?.message ?? `The server answered with status ${status}.`,
    status,
    error?.code ?? "unknown",
  );
}

const OFFLINE = "Can't reach the server. Check that the backend is running.";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api${path}`, { credentials: "include", ...init });
  } catch {
    throw new ApiError(OFFLINE, 0, "offline");
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw toApiError(response.status, body);
  return body as T;
}

export const api = {
  me: () => request<CurrentUser>("/auth/me"),
  login: (password: string) =>
    request("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    }),
  logout: () => request("/auth/logout", { method: "POST" }),
  listFiles: () => request<FileList>("/files"),
  deleteFile: (name: string) =>
    request(`/files/${encodeURIComponent(name)}`, { method: "DELETE" }),
  downloadUrl: (name: string) => `${API_URL}/api/files/${encodeURIComponent(name)}`,
  metrics: () => request<Snapshot>("/monitoring"),
  metricsHistory: () => request<MetricsHistory>("/monitoring/history"),
};

/** XMLHttpRequest, because fetch cannot report upload progress. */
export function uploadFile(
  file: File,
  onProgress: (sentBytes: number) => void,
): { done: Promise<FileInfo>; abort: () => void } {
  const xhr = new XMLHttpRequest();
  const done = new Promise<FileInfo>((resolve, reject) => {
    xhr.open("PUT", `${API_URL}/api/files/${encodeURIComponent(file.name)}`);
    xhr.withCredentials = true;
    xhr.responseType = "json";
    xhr.setRequestHeader("Content-Type", "application/octet-stream");
    xhr.upload.onprogress = (event) => onProgress(event.loaded);
    xhr.onload = () => {
      if (xhr.status === 201) resolve((xhr.response as { file: FileInfo }).file);
      else reject(toApiError(xhr.status, xhr.response));
    };
    xhr.onerror = () => reject(new ApiError(OFFLINE, 0, "offline"));
    xhr.onabort = () => reject(new ApiError("Upload cancelled.", 0, "cancelled"));
    xhr.send(file);
  });
  return { done, abort: () => xhr.abort() };
}
