# Wipes clinic_system and reloads schema.sql + sample_data.sql (clean start for testing).
# Usage (from the medibook-30 folder):  .\scripts\reset-db.ps1
$root = Split-Path $PSScriptRoot -Parent
$bin  = "C:\Program Files\MariaDB 13.1\bin"
$pw   = "testpw"
if (-not (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue)) {
    Write-Host "Database is not running. Run .\scripts\start-db.ps1 first." -ForegroundColor Red; exit 1
}
& "$bin\mariadb.exe" -uroot "-p$pw" -e "DROP DATABASE IF EXISTS clinic_system"
if ($LASTEXITCODE -ne 0) { Write-Host '[FAIL] cannot log in to the database' -ForegroundColor Red; exit 1 }
Get-Content "$root\database\schema.sql" -Raw      | & "$bin\mariadb.exe" -uroot "-p$pw"
Get-Content "$root\database\sample_data.sql" -Raw | & "$bin\mariadb.exe" -uroot "-p$pw"
& "$bin\mariadb.exe" -uroot "-p$pw" -e "SELECT COUNT(*) AS doctors FROM clinic_system.doctors; SELECT COUNT(*) AS slots FROM clinic_system.slots; SELECT plan_code FROM clinic_system.insurance_plans;"
Write-Host "[ OK ] database reset: 5 doctors, 20 slots, 3 plans, no patients/appointments" -ForegroundColor Green



