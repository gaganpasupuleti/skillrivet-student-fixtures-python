#!/usr/bin/env bash
# UNVERIFIED on macOS/Linux in Phase 2 (authored on Windows).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/app"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -e ".[dev]"
echo "PY-002 setup OK"