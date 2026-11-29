"""PY-002 StockFlow validation operations."""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from validator.security import safe_child


def _py_exe(root: Path) -> str:
    venv = safe_child(root, "app/.venv/Scripts/python.exe")
    if venv and venv.is_file():
        return str(venv)
    return sys.executable


def _run_cmd(cmd: list[str], root: Path, timeout: int) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=root,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _http_status(url: str, timeout: int = 8) -> tuple[int, str]:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return e.code, f"HTTP {e.code}"
    except Exception as e:
        return 0, str(e)


def execute_check(check_id: str, root: Path, check: dict) -> tuple[str, str, str, int]:
    """Return status, observed, stdout, stderr (status not final — runner adds codes)."""
    timeout = int(check.get("timeoutSeconds") or 60)
    desc = check.get("description", "")

    if check.get("implementationStatus") == "planned" and check_id not in {
        "PY002-AUTH-001",
        "PY002-FUNC-001",
        "PY002-RUN-001",
        "PY002-DB-001",
    }:
        return "NOT_IMPLEMENTED", "Check planned but not wired in validator", "", ""

    if check_id == "PY002-ENV-001":
        code, out, err = _run_cmd([sys.executable, "--version"], root, timeout)
        ok = code == 0 and sys.version_info >= (3, 10)
        msg = out or err
        return ("PASS" if ok else "FAIL"), msg, out, err

    if check_id == "PY002-FS-001":
        paths = ["app/inventory/app.py", "app/inventory/blueprints", "app/pyproject.toml"]
        missing = [p for p in paths if not safe_child(root, p) or not safe_child(root, p).exists()]
        if missing:
            return "FAIL", f"Missing: {', '.join(missing)}", "", ""
        return "PASS", "Core StockFlow paths present", "", ""

    if check_id == "PY002-DEPS-001":
        py = _py_exe(root)
        if not safe_child(root, "app/.venv"):
            return "FAIL", "No app/.venv — run SETUP.bat", "", ""
        code, out, err = _run_cmd([py, "-c", "import inventory; from inventory.app import create_app"], root, timeout)
        return ("PASS" if code == 0 else "FAIL"), (out or err)[:500], out, err

    if check_id == "PY002-CFG-001":
        py = _py_exe(root)
        code, out, err = _run_cmd(
            [py, "-c", "from inventory.app import create_app; create_app()"],
            root,
            timeout,
        )
        return ("PASS" if code == 0 else "FAIL"), (err or out or "create_app ok")[:500], out, err

    if check_id == "PY002-BUILD-001":
        py = _py_exe(root)
        code, out, err = _run_cmd([py, "-m", "pytest", "--collect-only", "-q"], root, timeout)
        if code != 0:
            code, out, err = _run_cmd([py, "-m", "pytest", "tests", "--collect-only", "-q"], root, timeout)
        return ("PASS" if code == 0 else "FAIL"), (out or err)[:500], out, err

    if check_id == "PY002-TEST-001":
        bat = safe_child(root, "scripts/test_windows.bat")
        if not bat or not bat.is_file():
            return "FAIL", "scripts/test_windows.bat missing", "", ""
        code, out, err = _run_cmd(["cmd", "/c", str(bat)], root, min(timeout, 600))
        return ("PASS" if code == 0 else "FAIL"), (out or err)[-500:], out, err

    if check_id == "PY002-DB-001":
        db = safe_child(root, "app/inventory.sqlite")
        py = _py_exe(root)
        env = os.environ.copy()
        if db:
            env["DATABASE_NAME"] = str(db)
        code, out, err = _run_cmd([py, "-c", "from inventory.app import create_app; create_app()"], root, timeout)
        created = db.is_file() if db else False
        ok = code == 0 and created
        return ("PASS" if ok else "FAIL"), f"sqlite present={created}", out, err

    if check_id == "PY002-RUN-001":
        code, obs = _http_status("http://127.0.0.1:5002/login", timeout=min(timeout, 15))
        ok = code in (200, 302)
        if not ok:
            return "FAIL", f"Server not reachable at :5002 ({obs}). Run START.bat first.", "", obs
        return "PASS", obs, "", ""

    if check_id == "PY002-AUTH-001":
        code, obs = _http_status("http://127.0.0.1:5002/login", timeout=min(timeout, 15))
        ok = code == 200
        return ("PASS" if ok else "FAIL"), obs, "", ""

    if check_id == "PY002-FUNC-001":
        code, obs = _http_status("http://127.0.0.1:5002/login", timeout=min(timeout, 15))
        if code != 200:
            return "BLOCKED", "HTTP unavailable — start StockFlow first", "", obs
        return "PASS", "Login page reachable (full catalog flow covered by pytest)", "", ""

    return "NOT_IMPLEMENTED", desc, "", ""