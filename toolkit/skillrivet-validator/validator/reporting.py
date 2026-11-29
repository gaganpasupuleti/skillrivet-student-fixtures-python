"""Structured validation reports."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from validator import REPORT_SCHEMA_VERSION, VALIDATOR_VERSION
from validator.security import redact_text


def build_report(
    *,
    project_id: str,
    package_version: str,
    application_version: str,
    mode: str,
    milestone: str | None,
    os_name: str,
    runtime_versions: dict,
    git_info: dict,
    scope: str,
    results: list[dict],
) -> dict:
    counts = {s: 0 for s in ("PASS", "FAIL", "BLOCKED", "SKIPPED", "NOT_IMPLEMENTED")}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    mandatory = [r for r in results if r.get("mandatory", True)]
    optional_counts = {s: 0 for s in ("PASS", "FAIL", "BLOCKED", "SKIPPED", "NOT_IMPLEMENTED")}
    for r in results:
        if not r.get("mandatory", True):
            optional_counts[r["status"]] = optional_counts.get(r["status"], 0) + 1

    if any(r["status"] == "FAIL" for r in mandatory):
        overall = "fail"
    elif mandatory and all(r["status"] == "PASS" for r in mandatory):
        overall = "pass"
    elif any(r["status"] == "NOT_IMPLEMENTED" for r in mandatory):
        overall = "incomplete"
    else:
        overall = "partial"

    started = results[0].get("_startedAt") if results else datetime.now(timezone.utc).isoformat()
    completed = datetime.now(timezone.utc).isoformat()

    return {
        "reportSchemaVersion": REPORT_SCHEMA_VERSION,
        "validatorVersion": VALIDATOR_VERSION,
        "reportId": str(uuid.uuid4()),
        "projectId": project_id,
        "learningPackageVersion": package_version,
        "applicationVersion": application_version,
        "learningMode": mode,
        "milestoneId": milestone,
        "scope": scope,
        "startedAt": started,
        "completedAt": completed,
        "operatingSystem": os_name,
        "runtimeVersions": runtime_versions,
        "git": {
            "commitSha": git_info.get("commitSha"),
            "uncommittedChanges": git_info.get("uncommittedChanges"),
            "isRepository": git_info.get("isRepo", False),
        },
        "disclaimer": "Self-reported local validation — not tamper-proof or final assessment.",
        "summary": {
            **counts,
            "overallLocalStatus": overall,
            "optionalCheckSummary": optional_counts,
        },
        "results": [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
    }


def write_reports(report: dict, root: Path) -> tuple[Path, Path]:
    out_dir = root / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "validation-report.json"
    txt_path = out_dir / "validation-summary.txt"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"SkillRivet validation {report['projectId']} ({report['learningPackageVersion']})",
        f"Overall: {report['summary']['overallLocalStatus']}",
        f"PASS={report['summary']['PASS']} FAIL={report['summary']['FAIL']} "
        f"BLOCKED={report['summary']['BLOCKED']} SKIPPED={report['summary']['SKIPPED']} "
        f"NOT_IMPLEMENTED={report['summary']['NOT_IMPLEMENTED']}",
        "",
    ]
    for r in report["results"]:
        lines.append(f"{r['checkId']}: {r['status']} — {r.get('description', '')[:80]}")
    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, txt_path


def redact_result_streams(result: dict) -> dict:
    for key in ("stdoutTail", "stderrTail", "observedBehavior"):
        if key in result and isinstance(result[key], str):
            result[key] = redact_text(result[key])[:4000]
    return result