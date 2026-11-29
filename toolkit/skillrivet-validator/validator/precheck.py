"""Load requirements manifest and validate readiness reports (Python path / Unix)."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from validator import VALIDATOR_VERSION

PRECHECK_VERSION = "1.0.0"
REPORT_SCHEMA = "1.0.0"


def load_requirements(project_id: str, package_version: str, root: Path | None = None) -> dict:
    if root:
        bundled = root / "toolkit" / "skillrivet-validator" / "requirements" / project_id / f"v{package_version}" / "requirements.json"
        if bundled.is_file():
            return json.loads(bundled.read_text(encoding="utf-8"))
    factory = Path(__file__).resolve().parents[1]
    path = factory / "requirements" / project_id / f"v{package_version}" / "requirements.json"
    return json.loads(path.read_text(encoding="utf-8"))


def validate_readiness_report(report: dict) -> list[str]:
    errors: list[str] = []
    if report.get("reportSchemaVersion") != REPORT_SCHEMA:
        errors.append("Invalid reportSchemaVersion")
    if report.get("projectId") not in ("PY-002", "JV-009"):
        errors.append("Invalid projectId")
    if not isinstance(report.get("results"), list):
        errors.append("Missing results")
    summary = report.get("summary") or {}
    passed = sum(1 for r in report.get("results", []) if r.get("status") == "PASS")
    if summary.get("PASS") not in (None, passed) and summary.get("PASS") != passed:
        errors.append("Summary PASS mismatch")
    return errors


def run_precheck(*, root: Path, project_id: str, package_version: str = "1.0.0") -> dict:
    """Simplified Unix precheck using same detectors as conceptually documented for PS1."""
    manifest = load_requirements(project_id, package_version, root)
    results: list[dict] = []

    def row(req: dict, status: str, obs: str) -> dict:
        return {
            "requirementId": req.get("id", "UNKNOWN"),
            "name": req.get("name", ""),
            "mandatory": bool(req.get("mandatory", True)),
            "category": req.get("category", ""),
            "stage": req.get("stage", ""),
            "status": status,
            "observedBehavior": obs[:500],
        }

    if sys.version_info >= (3, 10):
        py_req = next((r for r in manifest["requirements"] if r.get("detector") == "python-min" and r.get("mandatory")), None)
        if py_req:
            results.append(row(py_req, "PASS", platform.python_version()))
    else:
        for req in manifest["requirements"]:
            if req.get("detector") == "python-min" and req.get("mandatory"):
                results.append(row(req, "FAIL", platform.python_version()))

    if shutil.which("git"):
        g = next((r for r in manifest["requirements"] if r.get("detector") == "git"), None)
        if g:
            out = subprocess.check_output(["git", "--version"], text=True)
            results.append(row(g, "PASS", out.strip()))
    else:
        g = next((r for r in manifest["requirements"] if r.get("detector") == "git"), None)
        if g:
            results.append(row(g, "FAIL", "git missing"))

    if project_id == "JV-009" and shutil.which("java"):
        j = next((r for r in manifest["requirements"] if r.get("detector") == "java-min"), None)
        if j:
            proc = subprocess.run(["java", "-version"], capture_output=True, text=True)
            blob = (proc.stderr or proc.stdout)
            ok = "17" in blob
            results.append(row(j, "PASS" if ok else "FAIL", blob[:200]))

    mandatory = [r for r in results if r.get("mandatory")]
    fail = any(r["status"] == "FAIL" for r in mandatory)
    overall = "ready" if not fail and mandatory else ("not-ready" if fail else "partial")

    return {
        "reportSchemaVersion": REPORT_SCHEMA,
        "precheckVersion": PRECHECK_VERSION,
        "validatorVersion": VALIDATOR_VERSION,
        "projectId": project_id,
        "learningPackageVersion": package_version,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "operatingSystem": platform.platform(),
        "architecture": platform.machine(),
        "summary": {
            "overallReadinessStatus": overall,
            "PASS": sum(1 for r in results if r["status"] == "PASS"),
            "FAIL": sum(1 for r in results if r["status"] == "FAIL"),
            "WARN": 0,
            "SKIPPED": sum(1 for r in results if r["status"] == "SKIPPED"),
        },
        "results": results,
        "disclaimer": "Self-reported local precheck.",
    }