# PY-002 StockFlow setup (Phase 3 refurbished)

## Requirements

- Python **3.10+** (verified on **3.12.10**)
- Windows (scripts verified); macOS/Linux scripts **not** re-verified in Phase 3

## Quick start (Windows)

```bat
cd Python\skillrivet-python-projects\PY-002-inventory-management
scripts\setup_windows.bat
scripts\start_windows.bat
```

Open **http://127.0.0.1:5002/** → sign in (see credentials below).

Optional demo data:

```bat
cd app
.venv\Scripts\python.exe -m inventory.seed --reset --yes
```

`--reset` clears catalog tables only when `--yes` is supplied.

## Demo credentials (development only)

| User | Password | Role |
|------|----------|------|
| `admin` | `stockflow-dev` | Admin |
| `viewer` | `viewer-dev` | Viewer (after seed) |

Override bootstrap via `app/.env` from `app/.env.example`.

## Environment

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Flask session signing |
| `FLASK_RUN_PORT` | Default `5002` |
| `DATABASE_NAME` | SQLite path (default `app/inventory.sqlite`) |
| `FLASK_DEBUG` | `1` enables template auto-reload |

## Tests

```bat
scripts\test_windows.bat
```

Runs upstream `app/tests` (6) + SkillRivet `tests/` (6) = **12 passed** on 2026-11-29.

## Stop

```bat
scripts\stop_windows.bat
```