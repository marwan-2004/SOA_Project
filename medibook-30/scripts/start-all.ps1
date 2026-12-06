# One step: database + five services + website, then opens the browser.
$root = Split-Path $PSScriptRoot -Parent
& "$PSScriptRoot\start-db.ps1"
$bin = "C:\Program Files\MariaDB 13.1\bin"
$has = & "$bin\mariadb.exe" -uroot "-ptestpw" -N -e "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='clinic_system'" 2>$null
if ($has -ne "1") { Write-Host "First run: loading tables and sample data..."; & "$PSScriptRoot\reset-db.ps1" | Out-Null }
& "$PSScriptRoot\start-services.ps1"
if (Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "[skip] website already running (you stay logged in)"
} else {
    & "$PSScriptRoot\start-webapp.ps1"
    Start-Process "http://localhost:8080/medibook/"
}
Write-Host ""
Write-Host "READY. The website is open in your browser: http://localhost:8080/medibook/" -ForegroundColor Green
