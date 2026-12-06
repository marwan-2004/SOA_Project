@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command ".\scripts\stop-webapp.ps1; .\scripts\stop-services.ps1; .\scripts\stop-db.ps1"
echo.
pause
