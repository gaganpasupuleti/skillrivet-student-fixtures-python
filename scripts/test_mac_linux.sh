#!/usr/bin/env bash
# UNVERIFIED on macOS/Linux in Phase 2.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/app"
# shellcheck disable=SC1091
source .venv/bin/activate
pytest tests -q
cd "$ROOT"
pytest tests -q