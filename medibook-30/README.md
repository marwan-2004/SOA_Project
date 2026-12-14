# MediBook-30 — Clinic Appointment System (Team T = 30)

IS434 Service-Oriented Architecture project. One Java JSP/Servlet web app plus five Python Flask microservices sharing one MySQL database (`clinic_system`). Approach: **hand-written SQL with `mysql-connector-python`** (not the Lab 08 SQLAlchemy option).

**Repository:** https://github.com/marwan-2004/SOA_Project (the project is in the `medibook-30/` folder)

## Team
| # | Name | Student ID | Main contribution (from the Git history) |
|---|---|---|---|
| 1 | محمود خيري مرسي عبد الدايم — Mahmoud Khairy Morsy Abdel-Daiem | 20230371 | Billing plan endpoint, health check (GitHub: `Mahmoud9356`) |
| 2 | مروان ماجد ماهر سعد الدين الزبير — Marwan Maged Maher Saad El-Din El-Zubeir | 20230386 | Project structure, database schema and sample data, Doctor and Patient services, Appointment/Notification health endpoints (GitHub: `marwan-2004`) |
| 3 | يوسف احمد فتحي سعيد قشطه — Youssef Ahmed Fathy Said Qeshta | 20230573 | Billing quotes and invoices, orchestrated booking, doctor/slot pages, confirmation pages (GitHub: `Youssef-Keashta`) |
| 4 | مؤمن محمد محمود محمد يسري — Mo'men Mohamed Mahmoud Mohamed Yosri | 20230621 | Billing service (5003) checks, cross-service rules (JSON errors, T = 30 constants), repo layout, Postman collection, testing scripts and guides, delivery (GitHub: `Momen Yosri`) |

## Team parameters (T = 30)
| Parameter | Value | Where |
|---|---|---|
| Clinic name | `MediBook-30` | `services/*/config.py` (`CLINIC_NAME`) |
| Booking fee | `20 + 30 = 50.00` EGP | `BOOKING_FEE` |
| Loyalty threshold | `3 + (30 mod 3) = 3` visits | `LOYALTY_THRESHOLD` |
| Loyalty discount | 10% | `LOYALTY_DISCOUNT_RATE` |

## Layout
```
README.md
START-ALL.bat / STOP-ALL.bat / RESET-DATA.bat / STOP-DOCTOR-SERVICE.bat   one-click helpers (Windows)
PHASE2_TEST_RESULTS.md              recorded Phase 2 smoke-test results
database/   schema.sql, sample_data.sql
services/   appointment/ doctor/ billing/ patient/ notification/   (app.py, config.py, requirements.txt)
webapp/     JSP + Jakarta Servlets (Tomcat 10.1); settings in src/medibook.properties
postman/    medibook-30.postman_collection.json
scripts/    start/stop/reset helpers and smoke-test.ps1 (Phase 1 + Phase 2 checks)
```

## No hard-coded data
- Doctors, slots, prices, insurance plans, patients, appointments, invoices and notifications all come from the database through the services. The website shows only what the services return (for example the insurance plan list on the registration page is read from `GET /api/billing/plans`).
- The only seed data is `database/sample_data.sql` (5 doctors, their slots, 3 insurance plans). Patients are never inserted with SQL; register them through the website or `POST /api/patients/register`.
- Team constants live in one place per layer: `services/*/config.py` (clinic name, booking fee, loyalty threshold and rate, service URLs) and `webapp/src/medibook.properties` (clinic name, currency, service URLs). Servlets and JSPs read them through `AppConfig`; nothing is typed into the pages.

## Ports
Web app 8080 · Appointment 5001 · Doctor 5002 · Billing 5003 · Patient 5004 · Notification 5005 · MySQL 3306

## How to run
**Easiest (this laptop, Windows):** double-click `START-ALL.bat` (starts the database, the five services and the website and opens `http://localhost:8080/medibook/`). `STOP-ALL.bat` stops everything, `RESET-DATA.bat` restores clean sample data. Automated checks: `.\scripts\smoke-test.ps1` (results in `PHASE2_TEST_RESULTS.md`).

**Manually on any machine:**
1. **Database** (MySQL 8 / MariaDB):
   ```sql
   SOURCE database/schema.sql;
   SOURCE database/sample_data.sql;
   CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password';
   GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
   ```
2. **Services** — the DB password is read from the environment (it is not stored in the repo). In five terminals:
   ```powershell
   $env:DB_PASSWORD = "choose_a_password"
   cd services/<service>; pip install -r requirements.txt; python app.py
   ```
3. **Patients** — create them through the website (**Register**) or `POST /api/patients/register`. Do not insert patients with SQL.
4. **Web app** — compile `webapp/src` with `webapp/lib/servlet-api.jar` (or Tomcat's own `servlet-api.jar`) into `WEB-INF/classes` (include `medibook.properties`), deploy `webapp/web` to Tomcat 10.1 under `/medibook`, open `http://localhost:8080/medibook/`. `scripts/start-webapp.ps1` does exactly this.
5. **Postman** — import `postman/medibook-30.postman_collection.json`, run folders `00`–`06` top to bottom (or `newman run ...`). Folder `07` is for manual fault-injection checks and requires stopping the service named in each request.

## Conventions
- Every response is JSON. Every error is `{"error": {"code": "...", "message": "..."}}` — including unknown routes (404), wrong methods (405) and unexpected exceptions (500). No HTML error pages; Flask `debug` is off.
- Insurance plans: `GET /api/billing/plans` (list) and `GET /api/billing/plans/{code}` (one, case-insensitive, 404 if unknown).
- Status codes: 400 `VALIDATION_ERROR`, 401 `INVALID_CREDENTIALS`, 404 `NOT_FOUND`, 409 (`SLOT_NOT_AVAILABLE`, `EMAIL_EXISTS`, `INVALID_STATUS`, `INVOICE_EXISTS`), 503 `SERVICE_UNAVAILABLE`.
- Service-to-service calls use `requests` with a timeout; a dead dependency yields 503.
