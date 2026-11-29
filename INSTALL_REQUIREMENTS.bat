@echo off
setlocal
echo SkillRivet — install prerequisites (student must confirm each step)
echo This script does NOT silently install software.
echo.
echo 1. Open requirements guidance for your pilot in docs\SYSTEM_READINESS.md
echo 2. Use official links or winget only after reading the prompt.
echo.
set /p CONFIRM=Type YES to open Temurin JDK / Python docs in browser: 
if /i not "%CONFIRM%"=="YES" exit /b 0
start https://www.python.org/downloads/
start https://adoptium.net/
start https://git-scm.com/download/win
echo Opened official download pages. Close this window when done.
exit /b 0