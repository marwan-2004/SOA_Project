# Stops all five MediBook-30 services (ports 5001-5005).
# Usage (from the medibook-30 folder):  .\scripts\stop-services.ps1
foreach ($port in 5001..5005) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        $conns | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
        Write-Host "[stopped] port $port"
    } else {
        Write-Host "[idle]    port $port was not running"
    }
}
