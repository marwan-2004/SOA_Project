# Runs the main Phase 1 checks and prints PASS / FAIL for each.
# Services must be running first (.\scripts\start-services.ps1).
# Usage (from the medibook-30 folder):  .\scripts\smoke-test.ps1
$script:pass = 0; $script:fail = 0

function Check($label, $method, $url, $body, $expectStatus, $expectText) {
    try {
        $r = Invoke-WebRequest $url -Method $method -ContentType application/json -Body $body -UseBasicParsing
        $status = $r.StatusCode; $text = $r.Content
    } catch {
        if ($null -eq $_.Exception.Response) { $status = 0; $text = $_.Exception.Message }
        else { $status = [int]$_.Exception.Response.StatusCode; $text = $_.ErrorDetails.Message }
    }
    if ($status -eq $expectStatus -and $text -match $expectText) {
        Write-Host ("[PASS] {0}  (got {1})" -f $label, $status) -ForegroundColor Green; $script:pass++
    } else {
        Write-Host ("[FAIL] {0}  expected {1} containing '{2}', got {3}: {4}" -f $label, $expectStatus, $expectText, $status, $text) -ForegroundColor Red; $script:fail++
    }
}

$u = [guid]::NewGuid().ToString("N").Substring(0, 8)
$email = "smoke$u@test.com"
$reg = "{`"name`":`"Smoke Test`",`"email`":`"$email`",`"phone`":`"01000000000`",`"password`":`"Pass1234`",`"insurance_plan_code`":`"GOLD`"}"

Write-Host "--- Health ---"
foreach ($p in 5001..5005) { Check "GET :$p/health" GET "http://127.0.0.1:$p/health" $null 200 '"status":"UP"' }

Write-Host "--- Billing plans ---"
Check "plans (list)"      GET http://127.0.0.1:5003/api/billing/plans       $null 200 '"plan_code":"STAFF"'
Check "plans/BASIC"       GET http://127.0.0.1:5003/api/billing/plans/BASIC $null 200 '"coverage_percent":50'
Check "plans/gold"        GET http://127.0.0.1:5003/api/billing/plans/gold  $null 200 '"plan_code":"GOLD"'
Check "plans/STAFF"       GET http://127.0.0.1:5003/api/billing/plans/STAFF $null 200 '"max_coverage":300'
Check "plans/NOPE -> 404" GET http://127.0.0.1:5003/api/billing/plans/NOPE  $null 404 '"code":"NOT_FOUND"'

Write-Host "--- JSON errors on every service ---"
foreach ($p in 5001..5005) {
    Check "GET :$p/nope -> 404"     GET    "http://127.0.0.1:$p/nope"   $null 404 '"error"'
    Check "DELETE :$p/health -> 405" DELETE "http://127.0.0.1:$p/health" $null 405 'METHOD_NOT_ALLOWED'
}

Write-Host "--- Doctor ---"
Check "list doctors"      GET http://127.0.0.1:5002/api/doctors      $null 200 'Cardiology'
Check "doctor 9999 -> 404" GET http://127.0.0.1:5002/api/doctors/9999 $null 404 'NOT_FOUND'

Write-Host "--- Patient (201 / 409 / 400 / 401) ---"
Check "register -> 201"          POST http://127.0.0.1:5004/api/patients/register $reg 201 '"patient_id"'
Check "register again -> 409"    POST http://127.0.0.1:5004/api/patients/register $reg 409 'EMAIL_EXISTS'
Check "register bad -> 400"      POST http://127.0.0.1:5004/api/patients/register '{"name":"x"}' 400 'VALIDATION_ERROR'
Check "login ok -> 200"          POST http://127.0.0.1:5004/api/patients/login "{`"email`":`"$email`",`"password`":`"Pass1234`"}" 200 '"patient_id"'
Check "login wrong pw -> 401"    POST http://127.0.0.1:5004/api/patients/login "{`"email`":`"$email`",`"password`":`"wrong`"}" 401 'INVALID_CREDENTIALS'

Write-Host "--- Billing quote (400 / 404) ---"
Check "quote bad body -> 400"   POST http://127.0.0.1:5003/api/billing/quote '{"patient_id":"x"}' 400 'VALIDATION_ERROR'
Check "quote bad JSON -> 400"   POST http://127.0.0.1:5003/api/billing/quote 'not json' 400 'VALIDATION_ERROR'
Check "quote doctor 9999 -> 404" POST http://127.0.0.1:5003/api/billing/quote '{"patient_id":1,"doctor_id":9999}' 404 'NOT_FOUND'

Write-Host ""
Write-Host ("RESULT: {0} passed, {1} failed" -f $script:pass, $script:fail) -ForegroundColor $(if ($script:fail) { "Red" } else { "Green" })
Write-Host "(409 slot-booked, 503 and full booking: follow the manual steps in MANUAL_TESTING_GUIDE.md)"

