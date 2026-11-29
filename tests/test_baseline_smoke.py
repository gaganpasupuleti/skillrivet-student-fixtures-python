"""SkillRivet Phase 2 baseline smoke tests (project `tests/`, not upstream `app/tests/`)."""
import subprocess
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parent.parent / "app"
VENV_PYTHON = APP_DIR / ".venv" / "Scripts" / "python.exe"
if not VENV_PYTHON.is_file():
    VENV_PYTHON = APP_DIR / ".venv" / "bin" / "python"


@pytest.fixture(scope="module")
def app_client():
    if not VENV_PYTHON.is_file():
        pytest.skip("Run scripts/setup_windows.bat or setup_mac_linux.sh first")
    sys.path.insert(0, str(APP_DIR))
    from inventory.app import app as flask_app

    flask_app.config.update(TESTING=True, LOGIN_DISABLED=True, WTF_CSRF_ENABLED=False)
    with flask_app.test_client() as client:
        yield client


def test_core_routes_return_200(app_client):
    for path in ("/", "/product", "/location", "/movement"):
        res = app_client.get(path)
        assert res.status_code == 200, path


def test_upstream_integration_suite():
    if not VENV_PYTHON.is_file():
        pytest.skip("venv missing")
    proc = subprocess.run(
        [str(VENV_PYTHON), "-m", "pytest", "tests", "-q"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr