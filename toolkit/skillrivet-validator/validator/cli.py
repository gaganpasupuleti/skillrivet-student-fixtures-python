"""CLI entry: python -m validator.cli"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from validator import VALIDATOR_VERSION
from validator.environment import detect_project_id, read_skillrivet_marker
from validator.runner import run_validation
from validator.security import (
    validate_package_version,
    validate_project_id,
    validate_project_root,
    resolve_project_root,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SkillRivet local validator")
    parser.add_argument("--project-dir", type=str, help="Student project root")
    parser.add_argument("--project-id", type=str, help="PY-002 or JV-009")
    parser.add_argument("--package-version", type=str, default="1.0.0")
    parser.add_argument("--mode", type=str, default="ready-to-run")
    parser.add_argument("--milestone", type=str, default=None)
    parser.add_argument("--check", action="append", dest="checks", help="Single check id (repeatable)")
    parser.add_argument("--print-json", action="store_true")
    args = parser.parse_args(argv)

    root = resolve_project_root(args.project_dir)
    ok, msg = validate_project_root(root)
    if not ok:
        print(f"ERROR: {msg}", file=sys.stderr)
        return 2

    marker = read_skillrivet_marker(root) or {}
    project_id = args.project_id or marker.get("projectId") or detect_project_id(root, None)
    if not project_id:
        print("ERROR: Could not detect project ID. Pass --project-id PY-002 or JV-009.", file=sys.stderr)
        return 2
    ok, msg = validate_project_id(project_id)
    if not ok:
        print(f"ERROR: {msg}", file=sys.stderr)
        return 2
    ok, msg = validate_package_version(args.package_version)
    if not ok:
        print(f"ERROR: {msg}", file=sys.stderr)
        return 2

    report = run_validation(
        root=root,
        project_id=project_id,
        package_version=args.package_version,
        mode=marker.get("mode") or args.mode,
        milestone=args.milestone,
        check_ids=args.checks,
    )
    print(f"SkillRivet validator {VALIDATOR_VERSION} -> {root / 'reports'}")
    print(f"Overall: {report['summary']['overallLocalStatus']}")
    if args.print_json:
        print(json.dumps(report, indent=2))
    return 0 if report["summary"]["overallLocalStatus"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())