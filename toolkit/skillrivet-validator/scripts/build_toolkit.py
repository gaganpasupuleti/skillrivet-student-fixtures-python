#!/usr/bin/python3
"""Copy validator into a student project root (toolkit/skillrivet-validator)."""

from __future__ import annotations

import shutil
from pathlib import Path

VALIDATOR_ROOT = Path(__file__).resolve().parents[1]
FACTORY_ROOT = VALIDATOR_ROOT.parent
SRC_PKG = VALIDATOR_ROOT / "validator"


def install_toolkit(student_root: Path) -> Path:
    dest = student_root / "toolkit" / "skillrivet-validator"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(
        VALIDATOR_ROOT,
        dest,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "tests", ".pytest_cache"),
    )
    return dest


def bundle_learning_artifacts(student_root: Path, project_id: str, dest: Path) -> None:
    pkg = FACTORY_ROOT / "skillrivet-learning-content" / "projects" / project_id / "v1.0.0"
    checks_dest = dest / "checks" / project_id
    checks_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pkg / "checks/index.json", checks_dest / "index.json")
    meta_dest = dest / "meta" / project_id
    meta_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pkg / "project.json", meta_dest / "project.json")
    repairs_dest = dest / "repairs" / project_id
    repairs_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pkg / "repairs/index.json", repairs_dest / "index.json")


def copy_scripts(student_root: Path, project_id: str) -> None:
    import json

    toolkit_dest = student_root / "toolkit" / "skillrivet-validator"
    tpl = VALIDATOR_ROOT / "templates" / "windows"
    for name in ("PRECHECK.bat", "CHECK.bat", "CHECK_STEP.bat", "SUBMIT.bat", "INSTALL_REQUIREMENTS.bat", "UNINSTALL.bat"):
        src = tpl / name
        if src.is_file():
            shutil.copy2(src, student_root / name)
    pre_tpl = VALIDATOR_ROOT / "templates" / "mac-linux" / "precheck.sh"
    if pre_tpl.is_file():
        shutil.copy2(pre_tpl, student_root / "precheck.sh")
    req_src = VALIDATOR_ROOT / "requirements"
    if req_src.is_dir():
        shutil.copytree(req_src, toolkit_dest / "requirements", dirs_exist_ok=True)
    pre_ps = VALIDATOR_ROOT / "precheck"
    if pre_ps.is_dir():
        shutil.copytree(pre_ps, toolkit_dest / "precheck", dirs_exist_ok=True)
    marker = student_root / ".skillrivet"
    marker.mkdir(parents=True, exist_ok=True)
    (marker / "project.json").write_text(
        json.dumps(
            {
                "projectId": project_id,
                "learningPackageVersion": "1.0.0",
                "mode": "ready-to-run",
                "validatorVersion": "0.1.0",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    project_id = sys.argv[2] if len(sys.argv) > 2 else "PY-002"
    if not target:
        raise SystemExit("Usage: build_toolkit.py <student_project_root> [project_id]")
    dest = install_toolkit(target)
    bundle_learning_artifacts(target, project_id, dest)
    copy_scripts(target, project_id)
    print(f"Toolkit installed at {target}")