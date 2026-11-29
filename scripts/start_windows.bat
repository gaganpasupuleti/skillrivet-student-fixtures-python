@echo off
setlocal
cd /d "%~dp0..\app"
if not exist .venv\Scripts\python.exe (
  echo Run scripts\setup_windows.bat first
  exit /b 1
)
set FLASK_APP=inventory.app
set FLASK_DEBUG=1
if not defined FLASK_RUN_PORT set FLASK_RUN_PORT=5002
start "PY-002 Flask" /b .venv\Scripts\python.exe -m flask run --host 127.0.0.1 --port %FLASK_RUN_PORT%
echo PY-002 running at http://127.0.0.1:%FLASK_RUN_PORT%/
exit /b 0