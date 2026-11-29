@echo off
setlocal
if "%~1"=="" (
  echo Usage: CHECK_STEP.bat MILESTONE_ID
  echo Example: CHECK_STEP.bat PY002-M08
  exit /b 1
)
cd /d "%~dp0"
call "%~dp0CHECK.bat" --milestone %1
exit /b %ERRORLEVEL%