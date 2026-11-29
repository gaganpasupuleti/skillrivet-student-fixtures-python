@echo off
setlocal
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "PROJECT_ID=%SKILLRIVET_PROJECT_ID%"
if not defined PROJECT_ID (
  if exist "%ROOT%\.skillrivet\project.json" (
    set "SR_MARKER=%ROOT%\.skillrivet\project.json"
    for /f "delims=" %%i in ('powershell -NoProfile -Command "(Get-Content -LiteralPath $env:SR_MARKER -Raw | ConvertFrom-Json).projectId"') do set "PROJECT_ID=%%i"
  )
)
if not defined PROJECT_ID set "PROJECT_ID=PY-002"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%\toolkit\skillrivet-validator\precheck\windows\precheck.ps1" -ProjectRoot "%ROOT%" -ProjectId "%PROJECT_ID%"
exit /b %ERRORLEVEL%