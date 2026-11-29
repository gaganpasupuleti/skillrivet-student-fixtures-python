@echo off
setlocal
echo SkillRivet UNINSTALL — removes only local SkillRivet markers in this folder.
echo Does NOT remove Python, Java, Git or other system software.
set "ROOT=%~dp0"
if exist "%ROOT%reports\system-readiness.json" del /q "%ROOT%reports\system-readiness.json"
if exist "%ROOT%reports\validation-report.json" echo Leaving validation-report.json — delete manually if desired.
echo Done.
exit /b 0