"""Load check definitions and project metadata from factory learning-content."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path

from validator.security import ALLOWED_PROJECT_IDS


def factory_root() -> Path:
    return Path(__file__).resolve().parents[2]


def content_checks_path(project_id: str, version: str = "1.0.0") -> Path:
    return (
        factory_root()
        / "skillrivet-learning-content"
        / "projects"
        / project_id
        / f"v{version}"
        / "checks"
        / "index.json"
    )


def load_checks(project_id: str, version: str = "1.0.0", student_root: Path | None = None) -> list[dict]:
    if student_root:
        bundled = student_root / "toolkit" / "skillrivet-validator" / "checks" / project_id / "index.json"
        if bundled.is_file():
            return json.loads(bundled.read_text(encoding="utf-8"))["checks"]
    path = content_checks_path(project_id, version)
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["checks"]


def load_repairs(project_id: str, version: str = "1.0.0") -> list[dict]:
    path = (
        factory_root()
        / "skillrivet-learning-content"
        / "projects"
        / project_id
        / f"v{version}"
        / "repairs"
        / "index.json"
    )
    return json.loads(path.read_text(encoding="utf-8")).get("repairs", [])


def load_project_meta(project_id: str, version: str = "1.0.0", student_root: Path | None = None) -> dict:
    if student_root:
        bundled = student_root / "toolkit" / "skillrivet-validator" / "meta" / project_id / "project.json"
        if bundled.is_file():
            return json.loads(bundled.read_text(encoding="utf-8"))
    path = (
        factory_root()
        / "skillrivet-learning-content"
        / "projects"
        / project_id
        / f"v{version}"
        / "project.json"
    )
    return json.loads(path.read_text(encoding="utf-8"))


def runtime_versions() -> dict:
    versions = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "os": platform.platform(),
    }
    try:
        proc = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        jv = (proc.stderr or proc.stdout or "").strip().splitlines()
        versions["java"] = jv[0] if jv else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        versions["java"] = "unavailable"
    return versions


def read_skillrivet_marker(root: Path) -> dict | None:
    marker = root / ".skillrivet" / "project.json"
    if marker.is_file():
        return json.loads(marker.read_text(encoding="utf-8"))
    return None


def detect_project_id(root: Path, explicit: str | None) -> str | None:
    if explicit:
        return explicit if explicit in ALLOWED_PROJECT_IDS else None
    marker = read_skillrivet_marker(root)
    if marker and marker.get("projectId") in ALLOWED_PROJECT_IDS:
        return marker["projectId"]
    if (root / "app" / "inventory" / "app.py").is_file():
        return "PY-002"
    if (root / "app" / "pom.xml").is_file() and (root / "app" / "src" / "main" / "java").is_dir():
        return "JV-009"
    return None


def git_snapshot(root: Path) -> dict:
    info = {"commitSha": None, "uncommittedChanges": None, "isRepo": False}
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode == 0:
            info["isRepo"] = True
            info["commitSha"] = proc.stdout.strip()
        proc2 = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc2.returncode == 0:
            info["uncommittedChanges"] = bool(proc2.stdout.strip())
    except (OSError, subprocess.TimeoutExpired):
        pass
    return info