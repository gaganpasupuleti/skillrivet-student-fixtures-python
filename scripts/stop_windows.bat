@echo off
setlocal
if not defined FLASK_RUN_PORT set FLASK_RUN_PORT=5002
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":%FLASK_RUN_PORT% " ^| findstr LISTENING') do (
  taskkill /PID %%a /F >nul 2>&1
)
echo Stopped listeners on port %FLASK_RUN_PORT% (if any).
exit /b 0