@echo off
setlocal
cd /d "%~dp0"
call "%~dp0CHECK.bat"
if errorlevel 1 (
  echo Validation did not pass. Fix issues before submission prep.
)
echo.
echo Reports written to reports\validation-report.json
echo Import this file into SkillRivet at http://127.0.0.1:5193/submit
echo GitHub Actions assessment is NOT connected in this phase.
exit /b 0