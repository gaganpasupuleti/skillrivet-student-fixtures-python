@echo off
setlocal
set ROOT=%~dp0..
set PY=%ROOT%\app\.venv\Scripts\python.exe
if not exist "%PY%" (
  echo Run scripts\setup_windows.bat first
  exit /b 1
)
cd /d "%ROOT%\app"
"%PY%" -m pytest tests -q
if errorlevel 1 exit /b 1
cd /d "%ROOT%"
"%PY%" -m pytest tests -q
exit /b %ERRORLEVEL%