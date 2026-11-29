"""Map failed checks to repair KB entries."""

from __future__ import annotations

from validator.security import redact_text

UNKNOWN_REPAIR = "REP-UNKNOWN-000"


def classify_failure(check: dict, stdout: str, stderr: str, exit_code: int) -> tuple[str, list[str]]:
    """Return (errorCategory, repairIds)."""
    blob = redact_text(f"{stdout}\n{stderr}").lower()
    repairs = list(check.get("repairIds") or [])
    cats = check.get("failureCategories") or ["unknown"]
    category = cats[0]

    patterns: list[tuple[str, str, str | None]] = [
        ("not recognized as", "environment", "REP-GLOBAL-001"),
        ("python was not found", "environment", "REP-GLOBAL-001"),
        ("invalid target release: 17", "environment", "REP-GLOBAL-002"),
        ("modulenotfounderror", "dependencies", "REP-GLOBAL-003"),
        ("build failure", "build", "REP-GLOBAL-003"),
        ("address already in use", "runtime", None),
        ("port 5002", "runtime", "REP-PY002-001"),
        ("port 8080", "runtime", "REP-JV009-001"),
        ("database may be already in use", "database", "REP-JV009-001"),
        ("filelocked", "database", "REP-JV009-001"),
        ("syntaxerror", "syntax", None),
        ("compilation failure", "compilation", None),
        ("connection refused", "runtime", None),
        ("failed", "functional-behavior", None),
    ]
    for needle, cat, rid in patterns:
        if needle in blob:
            category = cat
            if rid and rid not in repairs:
                repairs.insert(0, rid)
            break

    if not repairs:
        repairs = [UNKNOWN_REPAIR]
    return category, repairs


def fingerprint(check_id: str, category: str, tail: str) -> str:
    import hashlib

    h = hashlib.sha256(f"{check_id}|{category}|{tail[:200]}".encode()).hexdigest()
    return h[:16]