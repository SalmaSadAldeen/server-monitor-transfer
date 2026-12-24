# Architecture

A private, single-user server monitoring and file transfer system.

## Decisions

- Backend: FastAPI, one worker process, managed by systemd.
- Frontend: Next.js + TypeScript, client-side only, static export served by Nginx.
- Nginx proxies `/api/*` to FastAPI. No Docker.
- No database, ORM, migrations, registration or user management.
- One user. The Argon2id password hash is in `ADMIN_PASSWORD_HASH`.
- Sessions are signed JWTs in an HttpOnly, SameSite=Strict cookie.
- Files are stored flat on the filesystem, outside the source code.
- All file and monitoring endpoints require authentication.
- Recent metrics are kept in memory only and are lost on restart.

## Backend layout

```
backend/app/
├── main.py                    app setup (to do)
├── core/
│   ├── config.py              settings from environment / .env
│   ├── security.py            password hashing, JWT, cookie
│   ├── errors.py              exceptions and JSON error responses
│   └── logging.py             log setup (later)
├── api/
│   ├── deps.py                authentication and service dependencies
│   └── routes/                auth, files, monitoring, health (to do)
├── schemas/
│   ├── auth.py
│   ├── files.py
│   └── monitoring.py
└── services/
    ├── file_service.py        validation and disk storage
    └── monitoring_service.py  psutil, cgroup, sampling (to do)
```

Dependencies point one way: routes -> deps -> services -> core / schemas.

## Upload

Raw request body -> temporary file in `tmp/` (size checked while streaming)
-> atomic hard link into `files/` without overwriting -> temporary file removed.
`tmp/` and `files/` must be on the same filesystem.
