"""Path and input safety for student project directories."""

from __future__ import annotations

import os
from pathlib import Path

ALLOWED_PROJECT_IDS = frozenset({"PY-002", "JV-009"})
ALLOWED_PACKAGE_VERSIONS = frozenset({"1.0.0"})


def resolve_project_root(path: str | None) -> Path:
    if not path:
        return Path.cwd().resolve()
    return Path(path).expanduser().resolve()


def validate_project_root(root: Path) -> tuple[bool, str]:
    if not root.exists():
        return False, f"Project directory does not exist: {root.name}"
    if not root.is_dir():
        return False, "Path is not a directory"
    # Heuristic: must look like SkillRivet student layout
    if (root / "app").is_dir():
        return True, ""
    if (root / "scripts").is_dir() and (root / "SETUP.bat").exists():
        return True, ""
    return False, "Unrecognized project layout (expected app/ or student SETUP.bat at root)"


def validate_project_id(project_id: str) -> tuple[bool, str]:
    if project_id not in ALLOWED_PROJECT_IDS:
        return False, f"Unsupported project ID {project_id!r}. Pilots: PY-002, JV-009."
    return True, ""


def validate_package_version(version: str) -> tuple[bool, str]:
    if version not in ALLOWED_PACKAGE_VERSIONS:
        return False, f"Unsupported learning package version {version!r} (expected 1.0.0)."
    return True, ""


def safe_child(root: Path, relative: str) -> Path | None:
    rel = relative.replace("\\", "/").lstrip("/")
    if ".." in rel.split("/"):
        return None
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target


def redact_text(text: str) -> str:
    home = os.path.expanduser("~")
    if home and len(home) > 2:
        text = text.replace(home, "~")
    import re

    text = re.sub(r"[A-Za-z]:\\Users\\[^\\]+", "~", text)
    # Windows user profile
    for var in ("USERPROFILE", "OneDrive"):
        val = os.environ.get(var, "")
        if val and val in text:
            text = text.replace(val, f"<{var}>")
    return text