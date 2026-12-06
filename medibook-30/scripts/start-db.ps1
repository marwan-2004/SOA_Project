# Starts the local test database (MariaDB) on this laptop. Creates it on first use.
# Usage (from the medibook-30 folder):  .\scripts\start-db.ps1
$root = Split-Path $PSScriptRoot -Parent
$bin  = "C:\Program Files\MariaDB 13.1\bin"
$data = "$root\.local-db"
$pw   = "testpw"          # local test password (root and clinic_user)

if (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "[skip] database already running on port 3306"; exit 0
}
$firstTime = -not (Test-Path "$data\mysql")
if ($firstTime) {
    Write-Host "First use: creating the local database folder (one time only)..."
    & "$bin\mysql_install_db.exe" --datadir="$data" --password=$pw | Out-Null
}
Start-Process "$bin\mariadbd.exe" -ArgumentList "--datadir=`"$data`"", "--port=3306" -WindowStyle Hidden
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 1
    & "$bin\mariadb.exe" -uroot "-p$pw" -e "SELECT 1" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { break }
}
if ($LASTEXITCODE -ne 0) { Write-Host "[FAIL] database did not start" -ForegroundColor Red; exit 1 }
& "$bin\mariadb.exe" -uroot "-p$pw" -e "CREATE USER IF NOT EXISTS 'clinic_user'@'localhost' IDENTIFIED BY '$pw'; GRANT ALL ON *.* TO 'clinic_user'@'localhost';"
Write-Host "[ OK ] database running on port 3306" -ForegroundColor Green
if ($firstTime) { Write-Host "Now run:  .\scripts\reset-db.ps1   (loads tables + sample data)" }



