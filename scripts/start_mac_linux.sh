#!/usr/bin/env bash
# UNVERIFIED on macOS/Linux in Phase 2.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/app"
# shellcheck disable=SC1091
source .venv/bin/activate
export FLASK_APP=inventory.app
export FLASK_DEBUG=1
export FLASK_RUN_PORT="${FLASK_RUN_PORT:-5002}"
flask run --host 127.0.0.1 --port "$FLASK_RUN_PORT"