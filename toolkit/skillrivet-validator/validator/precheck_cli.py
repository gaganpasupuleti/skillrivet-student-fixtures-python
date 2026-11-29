"""Unix precheck entry (Windows uses PowerShell precheck.ps1)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from validator.precheck import run_precheck


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--project-dir", required=True)
    p.add_argument("--project-id", required=True)
    p.add_argument("--package-version", default="1.0.0")
    args = p.parse_args(argv)
    root = Path(args.project_dir)
    report = run_precheck(root=root, project_id=args.project_id, package_version=args.package_version)
    path = root / "reports" / "system-readiness.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Overall: {report['summary']['overallReadinessStatus']}")
    status = report["summary"]["overallReadinessStatus"]
    return 0 if status == "ready" else (2 if status == "partial" else 1)


if __name__ == "__main__":
    raise SystemExit(main())