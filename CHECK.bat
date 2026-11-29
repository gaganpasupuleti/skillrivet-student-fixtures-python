@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%CD%"
set "PYTHONPATH=%~dp0toolkit\skillrivet-validator"
if not exist "%PYTHONPATH%\validator\cli.py" (
  echo ERROR: Validator toolkit missing. Re-download learning package or run factory build_toolkit.
  exit /b 2
)
python -m validator.cli --project-dir "%ROOT%" %*
set EXIT=%ERRORLEVEL%
if %EXIT% neq 0 echo See reports\validation-summary.txt
exit /b %EXIT%