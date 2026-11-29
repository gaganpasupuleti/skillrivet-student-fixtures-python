"""Execute checks with prerequisite blocking."""

from __future__ import annotations

import platform
from datetime import datetime, timezone

from validator.adapters import java_adapter, python_adapter
from validator.diagnostics import classify_failure, fingerprint
from validator.environment import (
    git_snapshot,
    load_checks,
    load_project_meta,
    runtime_versions,
)
from validator.reporting import build_report, redact_result_streams, write_reports

CHECK_ORDER = {
    "PY-002": [
        "PY002-ENV-001",
        "PY002-FS-001",
        "PY002-DEPS-001",
        "PY002-CFG-001",
        "PY002-DB-001",
        "PY002-BUILD-001",
        "PY002-TEST-001",
        "PY002-RUN-001",
        "PY002-AUTH-001",
        "PY002-FUNC-001",
    ],
    "JV-009": [
        "JV009-ENV-001",
        "JV009-FS-001",
        "JV009-DEPS-001",
        "JV009-BUILD-001",
        "JV009-DB-001",
        "JV009-TEST-001",
        "JV009-RUN-001",
        "JV009-WEB-001",
        "JV009-AUTH-001",
        "JV009-API-001",
    ],
}

DEFAULT_PREREQS = {
    "PY002-DEPS-001": ["PY002-ENV-001", "PY002-FS-001"],
    "PY002-CFG-001": ["PY002-DEPS-001"],
    "PY002-BUILD-001": ["PY002-DEPS-001"],
    "PY002-TEST-001": ["PY002-BUILD-001"],
    "PY002-RUN-001": ["PY002-TEST-001"],
    "PY002-AUTH-001": ["PY002-RUN-001"],
    "PY002-FUNC-001": ["PY002-RUN-001"],
    "PY002-DB-001": ["PY002-CFG-001"],
    "JV009-DEPS-001": ["JV009-ENV-001", "JV009-FS-001"],
    "JV009-BUILD-001": ["JV009-DEPS-001"],
    "JV009-TEST-001": ["JV009-BUILD-001"],
    "JV009-RUN-001": ["JV009-TEST-001"],
    "JV009-WEB-001": ["JV009-TEST-001"],
    "JV009-AUTH-001": ["JV009-RUN-001"],
    "JV009-API-001": ["JV009-AUTH-001"],
    "JV009-DB-001": ["JV009-BUILD-001"],
}


def _adapter(project_id: str):
    if project_id == "PY-002":
        return python_adapter.execute_check
    if project_id == "JV-009":
        return java_adapter.execute_check
    raise ValueError(project_id)


def _select_checks(checks: list[dict], milestone: str | None, only_ids: list[str] | None) -> list[dict]:
    if only_ids:
        idset = set(only_ids)
        return [c for c in checks if c["checkId"] in idset]
    if milestone:
        return [c for c in checks if c.get("milestoneId") == milestone]
    return checks


def run_validation(
    *,
    root,
    project_id: str,
    package_version: str,
    mode: str = "ready-to-run",
    milestone: str | None = None,
    check_ids: list[str] | None = None,
) -> dict:
    from pathlib import Path

    root = Path(root)
    checks_all = load_checks(project_id, package_version, root)
    checks = _select_checks(checks_all, milestone, check_ids)
    order = CHECK_ORDER.get(project_id, [])
    if order:
        rank = {cid: i for i, cid in enumerate(order)}
        checks.sort(key=lambda c: rank.get(c["checkId"], 999))
    execute = _adapter(project_id)
    meta = load_project_meta(project_id, package_version, root)
    app_version = meta.get("applicationVersion", "unknown")

    results: list[dict] = []
    status_by_id: dict[str, str] = {}
    started = datetime.now(timezone.utc).isoformat()

    for check in checks:
        cid = check["checkId"]
        prereqs = check.get("prerequisiteCheckIds") or DEFAULT_PREREQS.get(cid, [])
        blocked = [p for p in prereqs if status_by_id.get(p) not in ("PASS", "SKIPPED")]
        if blocked and prereqs:
            row = {
                "checkId": cid,
                "status": "BLOCKED",
                "description": check.get("description"),
                "expectedBehavior": check.get("expectedBehavior"),
                "observedBehavior": f"Blocked by failed prerequisite: {', '.join(blocked)}",
                "exitCode": None,
                "durationMs": 0,
                "repairIds": check.get("repairIds", []),
                "blockedBy": blocked,
                "mandatory": check.get(
                    "mandatory",
                    check.get("suitableForPublicLocalValidation", True),
                ),
                "category": check.get("category"),
                "_startedAt": started,
            }
            results.append(redact_result_streams(row))
            status_by_id[cid] = "BLOCKED"
            continue

        t0 = datetime.now(timezone.utc)
        try:
            status, observed, stdout, stderr = execute(cid, root, check)
        except Exception as exc:
            status, observed, stdout, stderr = "FAIL", str(exc), "", ""
        t1 = datetime.now(timezone.utc)
        duration_ms = int((t1 - t0).total_seconds() * 1000)

        error_category = check.get("category", "unknown")
        repairs = check.get("repairIds", [])
        diagnostic_code = None
        if status == "FAIL":
            error_category, repairs = classify_failure(check, stdout, stderr, 1)
            diagnostic_code = fingerprint(cid, error_category, observed)

        row = {
            "checkId": cid,
            "status": status,
            "description": check.get("description"),
            "expectedBehavior": check.get("expectedBehavior"),
            "observedBehavior": observed[:2000],
            "stdoutTail": (stdout or "")[-1500:],
            "stderrTail": (stderr or "")[-1500:],
            "exitCode": 0 if status == "PASS" else (1 if status == "FAIL" else None),
            "durationMs": duration_ms,
            "repairIds": repairs,
            "errorCategory": error_category,
            "diagnosticCode": diagnostic_code,
            "relevantPaths": check.get("relevantPaths", []),
            "mandatory": check.get(
                "mandatory",
                check.get("suitableForPublicLocalValidation", True),
            ),
            "category": check.get("category"),
            "_startedAt": started,
        }
        results.append(redact_result_streams(row))
        status_by_id[cid] = status

    git = git_snapshot(root)
    scope = "milestone" if milestone else "full"
    report = build_report(
        project_id=project_id,
        package_version=package_version,
        application_version=app_version,
        mode=mode,
        milestone=milestone,
        os_name=platform.platform(),
        runtime_versions=runtime_versions(),
        git_info=git,
        scope=scope,
        results=results,
    )
    write_reports(report, root)
    return report