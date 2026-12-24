# Server Monitor Transfer

A private, single-user web application for transferring files to and from a server and watching its resources live from the browser.

## Features

- Upload, list, search, sort, download and delete files
- Drag and drop upload with progress and cancel
- Live CPU, memory, disk and network monitoring with charts
- Password sign-in protecting all file and monitoring endpoints
- Light and dark themes, responsive layout

## Tech stack

| Part     | Technology                                                |
| -------- | --------------------------------------------------------- |
| Backend  | Python 3.12+, FastAPI, Uvicorn, psutil, pydantic-settings |
| Security | Argon2id password hashing, JWT in an HttpOnly cookie      |
| Frontend | Next.js (static export), React, TypeScript, Chart.js      |
| Storage  | The server filesystem. No database                        |

## Design decisions

- **Single user.** No registration or user management. The password hash lives in an environment variable.
- **No database.** The upload folder is the source of truth for the file list, and recent metrics are kept in memory.
- **Low resource use.** Built for a server with one CPU and 1.25 GiB of memory: one process, streamed file transfers and one shared metrics sampler.
- **Files stay outside the source code.**
- **Client-side frontend.** It builds to static files and needs no Node.js server to run.

## Project structure

```
backend/
  app/
    main.py                  application factory and lifecycle
    core/                    configuration, security, error handling
    api/
      deps.py                authentication and service dependencies
      routes/                auth, files, monitoring, health
    schemas/                 request and response models
    services/
      file_service.py        validation and disk storage
      monitoring_service.py  metric collection and sampling
  requirements.txt           runtime dependencies
  requirements-dev.txt       development tools
  pyproject.toml             Ruff and pytest configuration
frontend/
  src/
    app/                     login page and dashboard
    components/              auth, files, monitoring, ui
    hooks/                   useAuth, useFiles, useUpload, useMetrics, useTheme
    lib/                     API client, formatting, chart setup
    types/                   API types
docs/architecture.md
```

## How the backend works

A request goes through these layers:

```
route -> authentication dependency -> service -> disk or operating system
```

Routes handle HTTP only. The logic lives in the services.

### Startup

1. Settings are read from the environment and `backend/.env`, then validated. The app refuses to start on a missing or invalid value.
2. The storage folders are created and leftover partial uploads are removed.
3. The metrics sampler starts.

### Authentication

1. The password is checked against the stored Argon2id hash.
2. On success the server signs a JWT and sets it as an `HttpOnly`, `SameSite=Strict` cookie. JavaScript cannot read it.
3. Every file and monitoring request verifies the signature and expiry, and returns `401` if either fails.
4. Sign-in is limited to 5 attempts per client address in 5 minutes.

Logout removes the cookie. Because tokens are stateless, a copied token stays valid until it expires (60 minutes by default).

### Upload

The file is sent as the raw request body, not as a multipart form.

1. The filename is validated: path separators, `..`, hidden files, control characters and reserved names are rejected.
2. The server checks the declared size, that the name is free, and that at least 100 MB of disk space will remain.
3. The body is written chunk by chunk to a temporary file, counting bytes as they arrive.
4. The finished file is published into the upload folder in one atomic step that never overwrites an existing file.
5. The temporary file is removed, whether the upload succeeded or failed.

At most two uploads run at once. The dashboard sends one file at a time.

### Download, list and delete

- **Download** streams the file in chunks as an attachment.
- **List** reads the upload folder directly.
- **Delete** removes regular files only. Symbolic links are never followed.

### Monitoring

A single background task samples every 2 seconds and keeps the last 15 minutes in memory. Requests read the cached samples, so more open tabs do not mean more measuring.

| Metric         | Source                   | Meaning                                                               |
| -------------- | ------------------------ | --------------------------------------------------------------------- |
| CPU            | `psutil.cpu_percent`     | Busy percentage since the previous sample                             |
| Memory         | `psutil.virtual_memory`  | Used = total - available                                              |
| Disk           | `psutil.disk_usage`      | The partition holding the upload folder                               |
| Network        | `psutil.net_io_counters` | (current bytes - previous bytes) / elapsed seconds, loopback excluded |
| Uptime         | `psutil.boot_time`       | Current time - boot time                                              |
| Account limits | Linux cgroup v2 files    | CPU and memory limits and usage of the group running the app          |

**Server totals and account limits are different.** psutil reports the whole machine. To find the limits that apply to the application, the backend reads its group from `/proc/self/cgroup`, then reads `cpu.max`, `cpu.stat`, `memory.max` and `memory.current` under `/sys/fs/cgroup`, using the tightest limit found on that group or its parents. CPU pinning is also taken into account. Where cgroup v2 is not available, such as on Windows, these values are empty.

A metric that cannot be read is returned as `null` without affecting the others.

### Errors

All errors share one shape, and production responses hide internal details:

```json
{
  "error": {
    "code": "file_exists",
    "message": "A file with this name already exists.",
    "details": null
  }
}
```

## API

| Method and path                                 | Purpose                      | Sign-in required |
| ----------------------------------------------- | ---------------------------- | ---------------- |
| `POST /api/auth/login`                          | Sign in                      | No               |
| `GET /api/auth/me`                              | Current user                 | Yes              |
| `POST /api/auth/logout`                         | Sign out                     | No               |
| `GET /api/files`                                | List files                   | Yes              |
| `PUT /api/files/{name}`                         | Upload                       | Yes              |
| `GET /api/files/{name}`                         | Download                     | Yes              |
| `DELETE /api/files/{name}`                      | Delete                       | Yes              |
| `GET /api/monitoring`                           | Latest sample                | Yes              |
| `GET /api/monitoring/history`                   | Recent samples               | Yes              |
| `GET /api/monitoring/{cpu,memory,disk,network}` | One metric                   | Yes              |
| `GET /health`                                   | Liveness                     | No               |
| `GET /ready`                                    | Storage folders are writable | No               |

In development mode, interactive documentation is at `http://localhost:8000/api/docs`.

## Frontend

- The login page and dashboard call the API with cookies included.
- Metrics are loaded once from the history endpoint, then polled. Polling pauses while the tab is hidden.
- Uploads use `XMLHttpRequest` to report progress.
- The theme follows the system setting until you change it, and the choice is remembered in the browser.

Network charts are measured from the server's side: **Download** means the server is receiving (you are uploading), and **Upload** means it is sending.

## Running locally

Requirements: Python 3.12+ and Node.js 20.9+.

The commands below are for Windows PowerShell. On Linux or macOS, use `python3` instead of `py`, and `.venv/bin/python` instead of `.venv\Scripts\python`.

### 1. Install the backend

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

### 2. Create `backend/.env`

Generate a secret key:

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create the file with:

```
ENVIRONMENT=development
SECRET_KEY=paste-the-generated-key
CORS_ORIGINS=http://localhost:3000
```

Then generate your password hash:

```powershell
.venv\Scripts\python -c "from getpass import getpass; from app.core.security import hash_password; print(hash_password(getpass()))"
```

Add the result to `.env`, keeping the single quotes:

```
ADMIN_PASSWORD_HASH='$argon2id$...'
```

If you forget the password, generate a new hash, replace this line and restart the backend.

### 3. Start the backend

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload
```

### 4. Start the frontend (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Use `localhost`, not `127.0.0.1`, so the session cookie works.

## Configuration

Set these in `backend/.env` or as environment variables.

| Variable                      | Default                       | Description                             |
| ----------------------------- | ----------------------------- | --------------------------------------- |
| `SECRET_KEY`                  | required, 32+ characters      | Signs session tokens                    |
| `ADMIN_PASSWORD_HASH`         | required in production        | Argon2id hash of the password           |
| `ENVIRONMENT`                 | `production`                  | `development` or `production`           |
| `UPLOAD_DIR`                  | `~/server-monitor-data/files` | Absolute path outside the source code   |
| `MAX_UPLOAD_SIZE_BYTES`       | `1073741824` (1 GiB)          | Largest accepted file                   |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60`                          | Session length                          |
| `COOKIE_SECURE`               | `true`                        | Send the cookie over HTTPS only         |
| `CORS_ORIGINS`                | empty                         | Allowed frontend origins in development |
| `MONITORING_INTERVAL_SECONDS` | `2`                           | Time between samples                    |
| `MONITORING_HISTORY_SECONDS`  | `900`                         | History kept in memory                  |

Never commit `.env`. It is listed in `.gitignore`.

## Code checks

From `backend/`:

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```

From `frontend/`:

```powershell
npm run typecheck
npm run build
```
