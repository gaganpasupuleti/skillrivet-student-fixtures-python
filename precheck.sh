#!/bin/sh
# SkillRivet precheck — requires python3 for JSON report on Unix (install guidance in docs)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PID="${SKILLRIVET_PROJECT_ID:-PY-002}"
exec python3 -m validator.precheck_cli --project-dir "$ROOT" --project-id "$PID"