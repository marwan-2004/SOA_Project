from datetime import datetime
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
    return value.isoformat(sep=" ", timespec="seconds") if isinstance(value, datetime) else str(value) if value else None


def serialize(row):
    return {"appointment_id": row["appointment_id"], "patient_id": row["patient_id"],
            "doctor_id": row["doctor_id"], "slot_id": row["slot_id"], "reason": row["reason"],
            "status": row["status"], "created_at": format_ts(row.get("created_at")),
            "updated_at": format_ts(row.get("updated_at"))}


def call_get(service, path):
    try:
        response = requests.get(f"{SERVICE_URLS[service]}{path}", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service is unavailable", 503)
    if response.status_code == 404:
        return None, error_response("NOT_FOUND", f"Record not found in {service} service", 404)
    if response.status_code != 200:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service failed", 503)
    return response.json(), None


def release_slot(slot_id):
    try:
        requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{slot_id}/release", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        pass


def cancel_saved_appointment(appointment_id):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE appointments SET status='CANCELLED' WHERE appointment_id=%s", (appointment_id,))
        conn.commit()
    except mysql.connector.Error:
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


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

    patient, error = call_get("patient", f"/api/patients/{patient_id}")
    if error:
        return error
    slot, error = call_get("doctor", f"/api/slots/{slot_id}")
    if error:
        return error
    if int(slot["doctor_id"]) != doctor_id:
        return error_response("VALIDATION_ERROR", "Slot does not belong to the selected doctor", 400)

    try:
        reserve = requests.put(f"{SERVICE_URLS['doctor']}/api/slots/{slot_id}/reserve", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable while reserving the slot", 503)
    if reserve.status_code == 409:
        return error_response("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
    if reserve.status_code == 404:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if reserve.status_code != 200:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service could not reserve the slot", 503)

    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) VALUES (%s,%s,%s,%s,'CONFIRMED')",
                       (patient_id, doctor_id, slot_id, reason.strip()))
        conn.commit()
        appointment_id = cursor.lastrowid
        cursor.execute("SELECT * FROM appointments WHERE appointment_id=%s", (appointment_id,))
        appointment = serialize(cursor.fetchone())
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        release_slot(slot_id)
        return error_response("SERVICE_UNAVAILABLE", "Could not save appointment", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    try:
        invoice_response = requests.post(f"{SERVICE_URLS['billing']}/api/billing/invoices", json={
            "appointment_id": appointment_id, "patient_id": patient_id, "doctor_id": doctor_id
        }, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        invoice_response = None
    if invoice_response is None or invoice_response.status_code != 201:
        release_slot(slot_id)
        cancel_saved_appointment(appointment_id)
        return error_response("SERVICE_UNAVAILABLE", "Billing could not create the invoice; booking was rolled back", 503)
    invoice = invoice_response.json()

    doctor, _ = call_get("doctor", f"/api/doctors/{doctor_id}")
    notification = "FAILED"
    try:
        sent = requests.post(f"{SERVICE_URLS['notification']}/api/notifications/send",
                             json={"appointment_id": appointment_id, "type": "CONFIRMED"}, timeout=30)
        if sent.status_code == 201:
            notification = "SENT"
    except requests.RequestException:
        pass
    return jsonify({"appointment_id": appointment_id, "status": "CONFIRMED",
                    "doctor": {"doctor_id": doctor_id, "name": doctor.get("name") if doctor else "", "room": doctor.get("room") if doctor else ""},
                    "slot": {"slot_id": slot_id, "slot_date": slot["slot_date"], "start_time": slot["start_time"]},
                    "invoice": {"total": invoice["total"], "insurance_covered": invoice["insurance_covered"], "booking_fee": invoice["booking_fee"]},
                    "notification": notification}), 201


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
    if not patient_id:
        return error_response("VALIDATION_ERROR", "patient_id is required", 400)
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM appointments WHERE patient_id=%s ORDER BY appointment_id DESC", (patient_id,))
        return jsonify([serialize(row) for row in cursor.fetchall()]), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Appointment database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ---- Standard JSON error handlers (no HTML error pages) ----
_HTTP_ERROR_CODES = {
    400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED",
    415: "VALIDATION_ERROR", 500: "INTERNAL_ERROR",
}


@app.errorhandler(HTTPException)
def handle_http_exception(exc):
    status = exc.code or 500
    code = _HTTP_ERROR_CODES.get(status, "VALIDATION_ERROR" if status < 500 else "INTERNAL_ERROR")
    return jsonify({"error": {"code": code, "message": exc.description}}), status


@app.errorhandler(Exception)
def handle_unexpected_exception(exc):
    app.logger.exception("Unhandled error")
    return jsonify({"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error"}}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
