# Runs the main Phase 1 and Phase 2 checks and prints PASS / FAIL for each.
# Services must be running first (.\scripts\start-services.ps1).
# Usage (from the medibook-30 folder):  .\scripts\smoke-test.ps1
$script:pass = 0; $script:fail = 0; $script:lastText = ""

function Check($label, $method, $url, $body, $expectStatus, $expectText) {
    try {
        $r = Invoke-WebRequest $url -Method $method -ContentType application/json -Body $body -UseBasicParsing -TimeoutSec 10
        $status = $r.StatusCode; $text = $r.Content
    } catch {
        if ($null -eq $_.Exception.Response) { $status = 0; $text = $_.Exception.Message }
        else { $status = [int]$_.Exception.Response.StatusCode; $text = $_.ErrorDetails.Message }
    }
    $script:lastText = $text
    if ($status -eq $expectStatus -and $text -match $expectText) {
        Write-Host ("[PASS] {0}  (got {1})" -f $label, $status) -ForegroundColor Green; $script:pass++
    } else {
        Write-Host ("[FAIL] {0}  expected {1} containing '{2}', got {3}: {4}" -f $label, $expectStatus, $expectText, $status, $text) -ForegroundColor Red; $script:fail++
    }
}

function CheckCount($label, $actual, $expected) {
    if ($actual -eq $expected) {
        Write-Host ("[PASS] {0}  (got {1})" -f $label, $actual) -ForegroundColor Green; $script:pass++
    } else {
        Write-Host ("[FAIL] {0}  expected {1}, got {2}" -f $label, $expected, $actual) -ForegroundColor Red; $script:fail++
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
Check "plans/NOPE -> 404" GET http://127.0.0.1:5003/api/billing/plans/NOPE  $null 404 'NOT_FOUND'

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
$patientId = ($script:lastText | ConvertFrom-Json).patient_id
Check "register again -> 409"    POST http://127.0.0.1:5004/api/patients/register $reg 409 'EMAIL_EXISTS'
Check "register bad -> 400"      POST http://127.0.0.1:5004/api/patients/register '{"name":"x"}' 400 'VALIDATION_ERROR'
Check "login ok -> 200"          POST http://127.0.0.1:5004/api/patients/login "{`"email`":`"$email`",`"password`":`"Pass1234`"}" 200 '"patient_id"'
Check "login wrong pw -> 401"    POST http://127.0.0.1:5004/api/patients/login "{`"email`":`"$email`",`"password`":`"wrong`"}" 401 'INVALID_CREDENTIALS'

Write-Host "--- Billing quote (400 / 404) ---"
Check "quote bad body -> 400"   POST http://127.0.0.1:5003/api/billing/quote '{"patient_id":"x"}' 400 'VALIDATION_ERROR'
Check "quote bad JSON -> 400"   POST http://127.0.0.1:5003/api/billing/quote 'not json' 400 'VALIDATION_ERROR'
Check "quote doctor 9999 -> 404" POST http://127.0.0.1:5003/api/billing/quote '{"patient_id":1,"doctor_id":9999}' 404 'NOT_FOUND'

Write-Host "--- Phase 2 booking flow ---"
$doctors = Invoke-RestMethod -Uri 'http://127.0.0.1:5002/api/doctors' -TimeoutSec 10
$chosenDoctor = $null; $chosenSlot = $null
foreach ($doctor in $doctors) {
    $slots = Invoke-RestMethod -Uri "http://127.0.0.1:5002/api/doctors/$($doctor.doctor_id)/slots" -TimeoutSec 10
    $available = $slots | Where-Object { $_.status -eq 'AVAILABLE' } | Select-Object -First 1
    if ($available) { $chosenDoctor = $doctor; $chosenSlot = $available; break }
}
if ($null -eq $chosenDoctor -or $null -eq $chosenSlot) {
    Write-Host "[FAIL] no available slot found for Phase 2 booking" -ForegroundColor Red; $script:fail++
} else {
    $quoteBody = "{`"patient_id`":$patientId,`"doctor_id`":$($chosenDoctor.doctor_id)}"
    Check "quote success -> 200" POST http://127.0.0.1:5003/api/billing/quote $quoteBody 200 '"total"'
    $bookBody = "{`"patient_id`":$patientId,`"doctor_id`":$($chosenDoctor.doctor_id),`"slot_id`":$($chosenSlot.slot_id),`"reason`":`"Smoke test booking`"}"
    Check "book appointment -> 201" POST http://127.0.0.1:5001/api/appointments/book $bookBody 201 '"notification":"SENT"'
    $appointmentId = ($script:lastText | ConvertFrom-Json).appointment_id
    Check "get appointment -> 200" GET "http://127.0.0.1:5001/api/appointments/$appointmentId" $null 200 '"status":"CONFIRMED"'
    Check "invoice created -> 200" GET "http://127.0.0.1:5003/api/billing/invoices/$appointmentId" $null 200 '"status":"ISSUED"'
    $invoiceBody = "{`"appointment_id`":$appointmentId,`"patient_id`":$patientId,`"doctor_id`":$($chosenDoctor.doctor_id)}"
    Check "duplicate invoice -> 409" POST http://127.0.0.1:5003/api/billing/invoices $invoiceBody 409 'INVOICE_EXISTS'
    Check "already-booked slot -> 409" POST http://127.0.0.1:5001/api/appointments/book $bookBody 409 'SLOT_NOT_AVAILABLE'
    $notificationRows = Invoke-RestMethod -Uri "http://127.0.0.1:5005/api/notifications?patient_id=$patientId" -TimeoutSec 10
    $notes = @($notificationRows | Where-Object { $_.appointment_id -eq $appointmentId })
    CheckCount "notification rows for booking -> 2" $notes.Count 2
    $hasEmail = @($notes | Where-Object { $_.channel -eq 'EMAIL' }).Count -ge 1
    $hasSms = @($notes | Where-Object { $_.channel -eq 'SMS' }).Count -ge 1
    if ($hasEmail -and $hasSms) {
        Write-Host "[PASS] notification channels contain EMAIL and SMS" -ForegroundColor Green; $script:pass++
    } else {
        Write-Host "[FAIL] notification channels missing EMAIL or SMS" -ForegroundColor Red; $script:fail++
    }
    $otherDoctor = $doctors | Where-Object { $_.doctor_id -ne $chosenDoctor.doctor_id } | Select-Object -First 1
    if ($otherDoctor) {
        $mismatchBody = "{`"patient_id`":$patientId,`"doctor_id`":$($otherDoctor.doctor_id),`"slot_id`":$($chosenSlot.slot_id),`"reason`":`"Smoke mismatch`"}"
        Check "doctor-slot mismatch -> 400" POST http://127.0.0.1:5001/api/appointments/book $mismatchBody 400 'VALIDATION_ERROR'
    }
    Check "missing booking patient -> 400" POST http://127.0.0.1:5001/api/appointments/book "{`"doctor_id`":$($chosenDoctor.doctor_id),`"slot_id`":$($chosenSlot.slot_id),`"reason`":`"Smoke missing patient`"}" 400 'VALIDATION_ERROR'
    Check "notification invalid body -> 400" POST http://127.0.0.1:5005/api/notifications/send '{}' 400 'VALIDATION_ERROR'
    Check "notification appointment missing -> 404" POST http://127.0.0.1:5005/api/notifications/send '{"appointment_id":9999,"type":"CONFIRMED"}' 404 'NOT_FOUND'
}

Write-Host ""
Write-Host ("RESULT: {0} passed, {1} failed" -f $script:pass, $script:fail) -ForegroundColor $(if ($script:fail) { "Red" } else { "Green" })
Write-Host "Manual outage checks (invoice-failure compensation and notification-failure behavior) are in Postman folder 07."
