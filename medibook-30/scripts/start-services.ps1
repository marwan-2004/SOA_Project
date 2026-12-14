# Starts all five MediBook-30 services (hidden background windows).
# Usage (from the medibook-30 folder):  .\scripts\start-services.ps1
$root = Split-Path $PSScriptRoot -Parent

# Local test database password for this laptop (override by setting $env:DB_PASSWORD first).
if (-not $env:DB_PASSWORD) { $env:DB_PASSWORD = "testpw" }

# Find a Python that has the required packages (several Pythons may be installed).
$python = $null
$candidates = @("py", "python", "python3") | ForEach-Object { (Get-Command $_ -All -ErrorAction SilentlyContinue).Source } | Where-Object { $_ }
$candidates += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
foreach ($c in $candidates) {
    & $c -c "import flask, mysql.connector, requests" 2>$null
    if ($LASTEXITCODE -eq 0) { $python = $c; break }
}
if (-not $python) {
    Write-Host "No Python with the required packages was found." -ForegroundColor Red
    Write-Host "Run this once, then run this script again:"
    Write-Host "    python -m pip install flask mysql-connector-python requests"
    exit 1
}
Write-Host "Using Python: $python"

$services = [ordered]@{ appointment = 5001; doctor = 5002; billing = 5003; patient = 5004; notification = 5005 }

foreach ($name in $services.Keys) {
    $port = $services[$name]
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        Write-Host "[skip] $name already running on port $port"
        continue
    }
    Start-Process $python -ArgumentList "app.py" -WorkingDirectory "$root\services\$name" -WindowStyle Hidden
    Write-Host "[start] $name on port $port"
}

Start-Sleep -Seconds 5
Write-Host ""
foreach ($name in $services.Keys) {
    $port = $services[$name]
    try {
        $r = Invoke-WebRequest "http://localhost:$port/health" -UseBasicParsing -TimeoutSec 3
        Write-Host "[ OK ] $name ($port) -> $($r.Content.Trim())" -ForegroundColor Green
    } catch {
        Write-Host "[FAIL] $name ($port) did not answer. Check its console window and that MySQL is running." -ForegroundColor Red
    }
}
