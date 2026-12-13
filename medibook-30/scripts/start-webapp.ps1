# Compiles the JSP/Servlet web app, deploys it to the local Tomcat and starts Tomcat.
# Open in browser afterwards:  http://localhost:8080/medibook/
# Usage (from the medibook-30 folder):  .\scripts\start-webapp.ps1
$root   = Split-Path $PSScriptRoot -Parent
$jdk    = "C:\Program Files\Eclipse Adoptium\jdk-17.0.21.10002-hotspot"   # the older E:\SDKs\Java\jdk-17 makes Tomcat fail on this PC (socket bug)
$tomcat = "$root\.local-tomcat\apache-tomcat-10.1.62"
$app    = "$tomcat\webapps\medibook"

if (-not (Test-Path "$jdk\bin\javac.exe"))      { Write-Host "JDK not found at $jdk" -ForegroundColor Red; exit 1 }
if (-not (Test-Path "$tomcat\bin\catalina.bat")) { Write-Host "Tomcat not found at $tomcat" -ForegroundColor Red; exit 1 }

# 1. compile + deploy (fresh copy every time, so code changes are picked up)
if (Test-Path $app) { Remove-Item -Recurse -Force $app }
Copy-Item "$root\webapp\web" $app -Recurse
New-Item -ItemType Directory -Force "$app\WEB-INF\classes" | Out-Null
$sources = Get-ChildItem "$root\webapp\src" -Recurse -Filter *.java | ForEach-Object FullName
# libraries the app ships with (Tomcat already provides the servlet API)
New-Item -ItemType Directory -Force "$app\WEB-INF\lib" | Out-Null
$libs = @(Get-ChildItem "$root\webapp\lib" -Filter *.jar | Where-Object { $_.Name -ne "servlet-api.jar" })
$libs | Copy-Item -Destination "$app\WEB-INF\lib"
$classpath = (@("$tomcat\lib\servlet-api.jar") + $libs.FullName) -join ";"
& "$jdk\bin\javac.exe" -encoding UTF-8 -cp $classpath -d "$app\WEB-INF\classes" $sources
if ($LASTEXITCODE -ne 0) { Write-Host "[FAIL] compile error" -ForegroundColor Red; exit 1 }
Get-ChildItem "$root\webapp\src" -File | Where-Object { $_.Extension -ne ".java" } | Copy-Item -Destination "$app\WEB-INF\classes"
Write-Host "[ OK ] web app compiled and deployed"

# 2. start Tomcat (restart if already running so the new build loads)
if (Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue) {
    & "$PSScriptRoot\stop-webapp.ps1"; Start-Sleep -Seconds 3
}
New-Item -ItemType Directory -Force C:\medibook-tmp | Out-Null   # short temp path: Tomcat fails on this PC when the socket temp path has spaces/parentheses
$env:JAVA_OPTS = "-Djdk.net.unixdomain.tmpdir=C:\medibook-tmp"
$env:JAVA_HOME = $jdk; $env:CATALINA_HOME = $tomcat
Start-Process "$tomcat\bin\catalina.bat" -ArgumentList "run" -WindowStyle Hidden -WorkingDirectory "$tomcat\bin"
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    try { Invoke-WebRequest "http://localhost:8080/medibook/" -UseBasicParsing -TimeoutSec 2 | Out-Null; $up = $true; break } catch { $up = $false }
}
if ($up) { Write-Host "[ OK ] web app running:  http://localhost:8080/medibook/" -ForegroundColor Green }
else     { Write-Host "[FAIL] Tomcat did not answer. See $tomcat\logs\catalina*.log" -ForegroundColor Red }


