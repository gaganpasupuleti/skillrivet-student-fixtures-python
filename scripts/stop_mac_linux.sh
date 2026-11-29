#!/usr/bin/env bash
# UNVERIFIED — stops process listening on FLASK_RUN_PORT (default 5002).
set -euo pipefail
PORT="${FLASK_RUN_PORT:-5002}"
if command -v lsof >/dev/null 2>&1; then
  lsof -ti:"$PORT" | xargs -r kill
elif command -v fuser >/dev/null 2>&1; then
  fuser -k "$PORT/tcp" || true
else
  echo "Install lsof or fuser to stop port $PORT"
  exit 1
fi