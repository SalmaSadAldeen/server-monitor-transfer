// Mirrors the backend Pydantic schemas (backend/app/schemas).

export interface CurrentUser {
  username: string;
}

export interface FileInfo {
  name: string;
  size_bytes: number;
  modified_at: string;
}

export interface FileList {
  files: FileInfo[];
  total_count: number;
  total_size_bytes: number;
  max_upload_size_bytes: number;
}

export interface Snapshot {
  timestamp: string;
  cpu: { percent: number; logical_count: number } | null;
  memory: {
    total_bytes: number;
    used_bytes: number;
    available_bytes: number;
    percent: number;
  } | null;
  disk: {
    total_bytes: number;
    used_bytes: number;
    free_bytes: number;
    percent: number;
  } | null;
  network: {
    bytes_sent: number;
    bytes_received: number;
    send_rate: number | null;
    receive_rate: number | null;
  } | null;
  cgroup: {
    cpu_limit_cores: number | null;
    cpu_percent: number | null;
    memory_limit_bytes: number | null;
    memory_used_bytes: number | null;
  } | null;
  uptime_seconds: number | null;
}

export interface MetricsHistory {
  interval_seconds: number;
  samples: Snapshot[];
}
