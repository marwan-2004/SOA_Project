from datetime import datetime
import time
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request
import mysql.connector
import requests
from config import DB_CONFIG, REQUEST_TIMEOUT, SERVICE_URLS

app = Flask(__name__)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def format_ts(value):
    return value.strftime("%Y-%m-%d") if isinstance(value, datetime) else str(value) if value else None


def serialize(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": format_ts(row.get("created_at")),
        "updated_at": format_ts(row.get("updated_at")),
    }


def call_get(service, path):
    try:
        response = requests.get(f"{SERVICE_URLS[service]}{path}", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service is unavailable", 503)
    if response.status_code == 404:
        return None, error_response("NOT_FOUND", f"Record not found in {service} service", 404)
    if response.status_code != 200:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service failed", 503)
    try:
        return response.json(), None
    except ValueError:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service sent an invalid reply", 503)


def release_slot(slot_id, attempts=3):
    """Compensation: free a reserved slot. Returns False (and logs) if it could not be done."""
    for attempt in range(attempts):
        try:
            response = requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{slot_id}/release", timeout=REQUEST_TIMEOUT)
            # 409 INVALID_STATUS means the slot is already AVAILABLE, which is what we want
            if response.status_code in (200, 409):
                return True
            app.logger.error("Release of slot %s returned HTTP %s", slot_id, response.status_code)
        except requests.RequestException as exc:
            app.logger.error("Release of slot %s failed: %s", slot_id, exc)
        if attempt < attempts - 1:
            time.sleep(0.5)
    app.logger.critical("MANUAL FIX NEEDED: slot %s is still BOOKED", slot_id)
    return False


def cancel_saved_appointment(appointment_id):
    """Compensation: mark the appointment CANCELLED. Returns False (and logs) if it could not be done."""
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE appointments SET status='CANCELLED' WHERE appointment_id=%s", (appointment_id,))
        conn.commit()
        return True
    except mysql.connector.Error as exc:
        app.logger.critical("MANUAL FIX NEEDED: appointment %s could not be cancelled: %s", appointment_id, exc)
        return False
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def has_confirmed_appointment(slot_id):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM appointments WHERE slot_id=%s AND status='CONFIRMED' LIMIT 1", (slot_id,))
        return cursor.fetchone() is not None
    except mysql.connector.Error:
        return True  # unknown: do not free a slot that may belong to somebody
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def fail_booking(reason, slot_id, appointment_id=None):
    released = release_slot(slot_id)
    cancelled = cancel_saved_appointment(appointment_id) if appointment_id else True
    if released and cancelled:
        outcome = "the booking was rolled back"
    else:
        outcome = "the booking could not be fully rolled back, please contact the clinic"
        outcome += f" (slot {slot_id}" + (f", appointment {appointment_id})" if appointment_id else ")")
    return error_response("SERVICE_UNAVAILABLE", f"{reason}; {outcome}", 503)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "appointment", "status": "UP"}), 200


@app.route("/api/appointments", methods=["POST"])
@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)
    try:
        patient_id, doctor_id, slot_id = (int(data[key]) for key in ("patient_id", "doctor_id", "slot_id"))
        if min(patient_id, doctor_id, slot_id) < 1:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return error_response("VALIDATION_ERROR", "Positive patient_id, doctor_id, and slot_id are required", 400)
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return error_response("VALIDATION_ERROR", "reason is required", 400)
    if len(reason.strip()) > 255:
        return error_response("VALIDATION_ERROR", "reason must be at most 255 characters", 400)

    _, error = call_get("patient", f"/api/patients/{patient_id}")
    if error:
        return error
    slot, error = call_get("doctor", f"/api/slots/{slot_id}")
    if error:
        return error
    if int(slot["doctor_id"]) != doctor_id:
        return error_response("VALIDATION_ERROR", "Slot does not belong to the selected doctor", 400)

    try:
        reserve = requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{slot_id}/reserve", timeout=REQUEST_TIMEOUT)
    except requests.ConnectionError:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable while reserving the slot", 503)
    except requests.RequestException:
        # Timed out: the reservation may have happened anyway. Undo it only if the slot was free
        # before this request and no confirmed appointment uses it.
        if slot.get("status") == "AVAILABLE" and not has_confirmed_appointment(slot_id):
            release_slot(slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Doctor service timed out while reserving the slot", 503)
    if reserve.status_code == 409:
        return error_response("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
    if reserve.status_code == 404:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if reserve.status_code != 200:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service could not reserve the slot", 503)

    # The slot is reserved from here on: every failure below must undo it.
    appointment_id = None
    try:
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) VALUES (%s,%s,%s,%s,'CONFIRMED')",
                (patient_id, doctor_id, slot_id, reason.strip()),
            )
            conn.commit()
            appointment_id = cursor.lastrowid
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

        invoice_response = requests.post(
            f"{SERVICE_URLS['billing']}/api/billing/invoices",
            json={"appointment_id": appointment_id, "patient_id": patient_id, "doctor_id": doctor_id},
            timeout=REQUEST_TIMEOUT,
        )
        if invoice_response.status_code != 201:
            return fail_booking("Billing could not create the invoice", slot_id, appointment_id)
        body = invoice_response.json()
        invoice = {key: body[key] for key in ("total", "insurance_covered", "booking_fee")}
    except mysql.connector.Error as exc:
        app.logger.error("Could not save appointment: %s", exc)
        return fail_booking("Could not save the appointment", slot_id, appointment_id)
    except Exception:
        app.logger.exception("Booking failed after the slot was reserved")
        return fail_booking(
            "Billing is unavailable" if appointment_id else "Could not save the appointment",
            slot_id,
            appointment_id,
        )

    doctor, _ = call_get("doctor", f"/api/doctors/{doctor_id}")
    notification = "FAILED"
    try:
        sent = requests.post(
            f"{SERVICE_URLS['notification']}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
            timeout=REQUEST_TIMEOUT,
        )
        if sent.status_code == 201:
            notification = "SENT"
    except requests.RequestException:
        pass
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor_id,
            "name": doctor.get("name") if doctor else "",
            "room": doctor.get("room") if doctor else "",
        },
        "slot": {"slot_id": slot_id, "slot_date": slot["slot_date"], "start_time": slot["start_time"]},
        "invoice": invoice,
        "notification": notification,
    }), 201


@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM appointments WHERE appointment_id=%s", (appointment_id,))
        row = cursor.fetchone()
        if not row:
            return error_response("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
        return jsonify(serialize(row)), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = request.args.get("patient_id", type=int)
    doctor_id = request.args.get("doctor_id", type=int)
    target_date = request.args.get("date", type=str)

    if doctor_id is not None:
        if doctor_id < 1:
            return error_response("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM appointments WHERE doctor_id=%s ORDER BY appointment_id DESC",
                (doctor_id,),
            )
            rows = cursor.fetchall()
        except mysql.connector.Error:
            return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

        result = []
        for row in rows:
            item = serialize(row)
            slot_info, err = call_get("doctor", f"/api/slots/{row['slot_id']}")
            if err:
                return err
            item["slot"] = slot_info
            if target_date and slot_info.get("slot_date") != target_date.strip():
                continue
            patient_info, p_err = call_get("patient", f"/api/patients/{row['patient_id']}")
            if p_err:
                return p_err
            item["patient_name"] = patient_info.get("name", "")
            result.append(item)
        return jsonify(result), 200

    if not patient_id or patient_id < 1:
        return error_response("VALIDATION_ERROR", "patient_id or doctor_id is required", 400)

    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM appointments WHERE patient_id=%s ORDER BY appointment_id DESC",
            (patient_id,),
        )
        return jsonify([serialize(row) for row in cursor.fetchall()]), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def set_status(appointment_id, new_status, old_status):
    """Atomic status change. Returns the number of rows changed (0 = somebody else changed it first)."""
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE appointments SET status=%s WHERE appointment_id=%s AND status=%s",
                       (new_status, appointment_id, old_status))
        conn.commit()
        return cursor.rowcount
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def revert_status(appointment_id, current, original):
    """Compensation: put the status back. Returns False (and logs) if that failed too."""
    try:
        return set_status(appointment_id, original, current) == 1
    except mysql.connector.Error as exc:
        app.logger.critical("MANUAL FIX NEEDED: appointment %s is stuck as %s: %s", appointment_id, current, exc)
        return False


def reserve_slot(slot_id):
    try:
        return requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{slot_id}/reserve", timeout=REQUEST_TIMEOUT).status_code == 200
    except requests.RequestException:
        return False


def load_appointment(appointment_id):
    """Returns (row, error_response). Database trouble becomes a 503."""
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM appointments WHERE appointment_id=%s", (appointment_id,))
        row = cursor.fetchone()
    except mysql.connector.Error:
        return None, error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
    if not row:
        return None, error_response("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    return row, None


def notify(appointment_id, kind):
    """Best effort: the main action never fails because of a notification. Returns SENT or FAILED."""
    try:
        sent = requests.post(f"{SERVICE_URLS['notification']}/api/notifications/send",
                             json={"appointment_id": appointment_id, "type": kind}, timeout=REQUEST_TIMEOUT)
        return "SENT" if sent.status_code == 201 else "FAILED"
    except requests.RequestException:
        return "FAILED"


def reload_json(appointment_id, **extra):
    row, error = load_appointment(appointment_id)
    if error:
        return error
    body = serialize(row)
    body.update(extra)
    return jsonify(body), 200


@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    row, error = load_appointment(appointment_id)
    if error:
        return error
    if row["status"] != "CONFIRMED":
        return error_response("INVALID_STATUS", f"Cannot cancel appointment with status {row['status']}", 409)
    try:
        if set_status(appointment_id, "CANCELLED", "CONFIRMED") != 1:
            return error_response("INVALID_STATUS", "The appointment was changed by someone else", 409)
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)

    # Step 3: free the slot. If that fails nothing else has changed, so just undo the status.
    if not release_slot(row["slot_id"]):
        revert_status(appointment_id, "CANCELLED", "CONFIRMED")
        return error_response("SERVICE_UNAVAILABLE",
                              "The doctor service is unavailable; the appointment was not cancelled, please try again", 503)

    # Step 4: cancel the invoice. 409 = already cancelled, which is fine.
    try:
        inv = requests.put(f"{SERVICE_URLS['billing']}/api/billing/invoices/{appointment_id}/cancel", timeout=REQUEST_TIMEOUT)
        invoice_ok = inv.status_code in (200, 409)
        if inv.status_code == 404:
            app.logger.warning("Appointment %s had no invoice to cancel", appointment_id)
            invoice_ok = True
    except requests.RequestException:
        invoice_ok = False
    if not invoice_ok:
        if reserve_slot(row["slot_id"]) and revert_status(appointment_id, "CANCELLED", "CONFIRMED"):
            return error_response("SERVICE_UNAVAILABLE",
                                  "The billing service is unavailable; the appointment was not cancelled, please try again", 503)
        app.logger.critical("MANUAL FIX NEEDED: appointment %s cancelled but its invoice is still ISSUED", appointment_id)
        return error_response("SERVICE_UNAVAILABLE",
                              "The appointment was cancelled but its invoice could not be cancelled, please contact the clinic", 503)

    notify(appointment_id, "CANCELLED")
    return reload_json(appointment_id)


@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    row, error = load_appointment(appointment_id)
    if error:
        return error
    if row["status"] != "CONFIRMED":
        return error_response("INVALID_STATUS", f"Cannot complete appointment with status {row['status']}", 409)
    try:
        if set_status(appointment_id, "COMPLETED", "CONFIRMED") != 1:
            return error_response("INVALID_STATUS", "The appointment was changed by someone else", 409)
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)

    try:
        visit = requests.put(f"{SERVICE_URLS['patient']}/api/patients/{row['patient_id']}/visits", timeout=REQUEST_TIMEOUT)
        visit_status = visit.status_code
    except requests.RequestException:
        visit_status = None
    if visit_status != 200:
        # The visit was not counted: undo the status so the doctor can simply try again.
        revert_status(appointment_id, "COMPLETED", "CONFIRMED")
        if visit_status == 404:
            return error_response("NOT_FOUND", f"Patient {row['patient_id']} not found", 404)
        return error_response("SERVICE_UNAVAILABLE",
                              "The patient service is unavailable; the appointment was not completed, please try again", 503)

    notify(appointment_id, "COMPLETED")
    return reload_json(appointment_id)


@app.route("/api/appointments/<int:appointment_id>/reschedule", methods=["PUT"])
def reschedule_appointment(appointment_id):
    """F2: move a CONFIRMED appointment to another slot of the same doctor."""
    data = request.get_json(silent=True)
    try:
        new_slot_id = int(data["new_slot_id"])
        if new_slot_id < 1:
            raise ValueError()
    except (TypeError, KeyError, ValueError):
        return error_response("VALIDATION_ERROR", "A positive new_slot_id is required", 400)

    row, error = load_appointment(appointment_id)
    if error:
        return error
    if row["status"] != "CONFIRMED":
        return error_response("INVALID_STATUS", f"Cannot reschedule appointment with status {row['status']}", 409)
    old_slot_id = row["slot_id"]
    if new_slot_id == old_slot_id:
        return error_response("VALIDATION_ERROR", "The appointment is already in that slot", 400)
    new_slot, error = call_get("doctor", f"/api/slots/{new_slot_id}")
    if error:
        return error
    if int(new_slot["doctor_id"]) != int(row["doctor_id"]):
        return error_response("VALIDATION_ERROR", "An appointment can only be moved to a slot of the same doctor", 400)

    # 1. reserve the new slot first
    try:
        reserve = requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{new_slot_id}/reserve", timeout=REQUEST_TIMEOUT)
    except requests.ConnectionError:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
    except requests.RequestException:
        if new_slot.get("status") == "AVAILABLE" and not has_confirmed_appointment(new_slot_id):
            release_slot(new_slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Doctor service timed out", 503)
    if reserve.status_code == 409:
        return error_response("SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is already booked", 409)
    if reserve.status_code == 404:
        return error_response("NOT_FOUND", f"Slot {new_slot_id} not found", 404)
    if reserve.status_code != 200:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service could not reserve the slot", 503)

    # 2. release the old slot
    if not release_slot(old_slot_id):
        release_slot(new_slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Could not free the old slot; the appointment was not moved", 503)

    # 3. point the appointment at the new slot
    conn = cursor = None
    moved = False
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE appointments SET slot_id=%s WHERE appointment_id=%s AND status='CONFIRMED' AND slot_id=%s",
                       (new_slot_id, appointment_id, old_slot_id))
        conn.commit()
        moved = cursor.rowcount == 1
    except mysql.connector.Error as exc:
        app.logger.error("Could not move appointment %s: %s", appointment_id, exc)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
    if not moved:
        # undo: take the old slot back and free the new one
        if not reserve_slot(old_slot_id):
            app.logger.critical("MANUAL FIX NEEDED: appointment %s lost its old slot %s", appointment_id, old_slot_id)
        release_slot(new_slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Could not save the change; the appointment was not moved", 503)

    # 4. notify (best effort)
    return reload_json(appointment_id, notification=notify(appointment_id, "RESCHEDULED"))


# ---- Standard JSON error handlers (no HTML error pages) ----
_HTTP_ERROR_CODES = {
    400: "VALIDATION_ERROR",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    415: "VALIDATION_ERROR",
    500: "INTERNAL_ERROR",
}


@app.errorhandler(HTTPException)
def handle_http_exception(exc):
    status = exc.code or 500
    code = _HTTP_ERROR_CODES.get(status, "VALIDATION_ERROR" if status < 500 else "INTERNAL_ERROR")
    return jsonify({"error": {"code": code, "message": exc.description}}), status


@app.errorhandler(mysql.connector.Error)
def handle_database_error(exc):
    app.logger.error("Database error: %s", exc)
    return jsonify({"error": {"code": "SERVICE_UNAVAILABLE", "message": "Database is unavailable"}}), 503


@app.errorhandler(Exception)
def handle_unexpected_exception(exc):
    app.logger.exception("Unhandled error")
    return jsonify({"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error"}}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
