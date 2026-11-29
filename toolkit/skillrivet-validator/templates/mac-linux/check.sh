#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$ROOT/toolkit/skillrivet-validator"
cd "$ROOT"
python3 -m validator.cli --project-dir "$ROOT" "$@"