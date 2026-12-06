@echo off
cd /d "%~dp0"
echo This deletes all patients/appointments made during testing and restores the sample data.
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\reset-db.ps1
echo.
pause
