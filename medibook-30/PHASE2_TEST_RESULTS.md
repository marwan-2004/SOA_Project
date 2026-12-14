# MediBook-30 — Phase 2 Test Results

**Team:** T = 30  
**Test date:** 2026-12-14  
**Environment:** Windows, MySQL 8.0 (`MySQL80`) on port 3306, Flask services on ports 5001–5005, Tomcat web app on port 8080.  
**Command run:** `.\scripts\smoke-test.ps1` from the `medibook-30` folder.

## Automated smoke-test result

**Result: 42 passed, 0 failed.**

The updated smoke test covers:

- Health checks for all five services.
- Billing plan lookup and error handling.
- JSON 404 and 405 responses.
- Doctor listing and not-found handling.
- Patient registration, duplicate-email, validation, login, and bad-credential cases.
- Billing quote validation and doctor-not-found cases.
- Phase 2 booking flow:
  - Successful quote.
  - Successful booking through `POST /api/appointments/book`.
  - Appointment lookup.
  - Invoice creation and retrieval.
  - Duplicate invoice conflict (`409 INVOICE_EXISTS`).
  - Already-booked slot conflict (`409 SLOT_NOT_AVAILABLE`).
  - Two notification rows with EMAIL and SMS channels.
  - Doctor-slot mismatch.
  - Booking with a missing patient ID.
  - Notification validation and missing-appointment errors.

### Recorded output

```text
--- Health ---
[PASS] GET :5001/health  (got 200)
[PASS] GET :5002/health  (got 200)
[PASS] GET :5003/health  (got 200)
[PASS] GET :5004/health  (got 200)
[PASS] GET :5005/health  (got 200)
--- Billing plans ---
[PASS] plans (list)  (got 200)
[PASS] plans/BASIC  (got 200)
[PASS] plans/gold  (got 200)
[PASS] plans/STAFF  (got 200)
[PASS] plans/NOPE -> 404  (got 404)
--- JSON errors on every service ---
[PASS] GET :5001/nope -> 404  (got 404)
[PASS] DELETE :5001/health -> 405  (got 405)
[PASS] GET :5002/nope -> 404  (got 404)
[PASS] DELETE :5002/health -> 405  (got 405)
[PASS] GET :5003/nope -> 404  (got 404)
[PASS] DELETE :5003/health -> 405  (got 405)
[PASS] GET :5004/nope -> 404  (got 404)
[PASS] DELETE :5004/health -> 405  (got 405)
[PASS] GET :5005/nope -> 404  (got 404)
[PASS] DELETE :5005/health -> 405  (got 405)
--- Doctor ---
[PASS] list doctors  (got 200)
[PASS] doctor 9999 -> 404  (got 404)
--- Patient (201 / 409 / 400 / 401) ---
[PASS] register -> 201  (got 201)
[PASS] register again -> 409  (got 409)
[PASS] register bad -> 400  (got 400)
[PASS] login ok -> 200  (got 200)
[PASS] login wrong pw -> 401  (got 401)
--- Billing quote (400 / 404) ---
[PASS] quote bad body -> 400  (got 400)
[PASS] quote bad JSON -> 400  (got 400)
[PASS] quote doctor 9999 -> 404  (got 404)
--- Phase 2 booking flow ---
[PASS] quote success -> 200  (got 200)
[PASS] book appointment -> 201  (got 201)
[PASS] get appointment -> 200  (got 200)
[PASS] invoice created -> 200  (got 200)
[PASS] duplicate invoice -> 409  (got 409)
[PASS] already-booked slot -> 409  (got 409)
[PASS] notification rows for booking -> 2  (got 2)
[PASS] notification channels contain EMAIL and SMS
[PASS] doctor-slot mismatch -> 400  (got 400)
[PASS] missing booking patient -> 400  (got 400)
[PASS] notification invalid body -> 400  (got 400)
[PASS] notification appointment missing -> 404  (got 404)

RESULT: 42 passed, 0 failed
```

## Additional Postman error-case verification

The newly added Postman error-case requests were also checked directly against the running services:

- Quote missing `doctor_id` → `400`
- Quote missing `patient_id` → `400`
- Quote unknown doctor → `404`
- Invoice create validation error → `400`
- Invoice create with missing patient → `404`
- Booking missing `slot_id` → `400`
- Booking unknown slot → `404`
- Notification with unknown appointment → `404`

## Phase 2 acceptance-flow verification

The acceptance-flow requests in Postman folder `06 Phase 2 Acceptance Flow` were exercised manually against the running services during verification. Confirmed results included:

- Patient registration and login through the web app session.
- Billing quote success and expected T = 30 totals.
- Booking through `POST /api/appointments/book` and the `POST /api/appointments` alias, both returning `201`.
- Appointment lookup and patient appointment-list lookup.
- Invoice lookup and duplicate-invoice conflict (`409 INVOICE_EXISTS`).
- Notification send and notification listing, with EMAIL and SMS rows.
- Browser/session booking flow through the deployed JSP/Servlet pages, including confirmation details and total EGP 300.
- Live loyalty-threshold check: no discount at 2 completed visits; EGP 60 discount, EGP 432 coverage, and EGP 158 total at 3 completed visits.

These checks were not executed through a Postman/Newman runner; they were run against the same endpoints the collection uses.

## Manual fault-injection checks

The Postman collection includes folder **`07 Manual Fault Injection (stop the named service)`** for cases that require a dependency to be deliberately unavailable:

- Booking invoice-failure compensation, with Billing stopped.
- Notification-failure booking behavior, with Notification stopped.
- Billing quote dependency failure, with Doctor or Patient stopped.
- Notification dependency failure, with Appointment stopped.

These requests are not part of the automated smoke-test run because they require stopping running services. Run them only in that controlled situation.

## Postman collection status

The collection is validated as JSON and includes Phase 2 success, validation, not-found, conflict, and manual fault-injection requests. Its acceptance flow captures patient, appointment, invoice, and notification IDs in collection variables. The direct invoice-creation test uses a generated appointment ID because normal booking creates invoices automatically; it leaves a synthetic invoice row when run.
