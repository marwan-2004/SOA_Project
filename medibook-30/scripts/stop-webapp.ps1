# Stops the local Tomcat (web app on port 8080).
$p = Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
if ($p) { $p | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }; Write-Host "[stopped] web app (port 8080)" }
else    { Write-Host "[idle]    web app was not running" }
