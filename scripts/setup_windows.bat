@echo off
setlocal
cd /d "%~dp0..\app"
if not exist .venv python -m venv .venv
call .venv\Scripts\python.exe -m pip install -q -e ".[dev]"
if errorlevel 1 (
  echo PY-002 setup failed: pip install
  exit /b 1
)
echo PY-002 setup OK. Start with scripts\start_windows.bat
exit /b 0