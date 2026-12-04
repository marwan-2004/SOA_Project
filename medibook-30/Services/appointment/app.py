from datetime import datetime
from flask import Flask, jsonify, request
import mysql.connector
import requests
from config import DB_CONFIG, REQUEST_TIMEOUT, SERVICE_URLS

app = Flask(__name__)


def error_response(code, message, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def format_ts(val):
    if isinstance(val, datetime):
        return val.isoformat(sep=" ", timespec="seconds")
    return str(val) if val is not None else None


def serialize_appointment(row):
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


def release_slot_safely(slot_id):
    base_doctor_url = SERVICE_URLS.get("doctor", "http://localhost:5002")
    try:
        requests.put(f"{base_doctor_url}/api/slots/{slot_id}/release", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        pass


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "appointment", "status": "UP"}), 200


@app.route("/api/appointments", methods=["POST"])
def create_appointment():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    slot_id = data.get("slot_id")
    reason = data.get("reason", "General Consultation")

    try:
        patient_id = int(patient_id)
        doctor_id = int(doctor_id)
        slot_id = int(slot_id)
    except (TypeError, ValueError):
        return error_response(
            "VALIDATION_ERROR",
            "patient_id, doctor_id, and slot_id must be valid integers",
            400,
        )

    if reason is not None and not isinstance(reason, str):
        return error_response("VALIDATION_ERROR", "reason must be a string", 400)
    reason_clean = reason.strip() if isinstance(reason, str) and reason.strip() else "General Consultation"

    patient_base = SERVICE_URLS.get("patient", "http://localhost:5004")
    doctor_base = SERVICE_URLS.get("doctor", "http://localhost:5002")

    # 1. Verify patient exists
    try:
        p_resp = requests.get(f"{patient_base}/api/patients/{patient_id}", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Patient service is unavailable", 503)

    if p_resp.status_code == 404:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)
    if p_resp.status_code >= 500:
        return error_response("SERVICE_UNAVAILABLE", "Patient service failed", 503)
    if p_resp.status_code != 200:
        return error_response("VALIDATION_ERROR", f"Invalid patient {patient_id}", 400)

    # 2. Verify slot belongs to doctor and reserve it
    try:
        s_resp = requests.get(f"{doctor_base}/api/slots/{slot_id}", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    if s_resp.status_code == 404:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if s_resp.status_code >= 500:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service failed", 503)

    slot_data = s_resp.json() if s_resp.content else {}
    if int(slot_data.get("doctor_id", -1)) != doctor_id:
        return error_response(
            "VALIDATION_ERROR",
            f"Slot {slot_id} does not belong to doctor {doctor_id}",
            400,
        )

    try:
        r_resp = requests.put(f"{doctor_base}/api/slots/{slot_id}/reserve", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable while reserving slot", 503)

    if r_resp.status_code == 409:
        return error_response("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
    if r_resp.status_code == 404:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if r_resp.status_code >= 500:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service failed to reserve slot", 503)
    if r_resp.status_code != 200:
        return error_response("VALIDATION_ERROR", f"Cannot reserve slot {slot_id}", 400)

    # 3. Insert appointment into MySQL
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (patient_id, doctor_id, slot_id, reason_clean, "CONFIRMED"),
        )
        conn.commit()

        new_id = cursor.lastrowid
        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at
            FROM appointments
            WHERE appointment_id = %s
            """,
            (new_id,),
        )
        created = cursor.fetchone()
        return jsonify(serialize_appointment(created)), 201

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        release_slot_safely(slot_id)
        return error_response("DATABASE_ERROR", f"Database error: {err}", 500)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = request.args.get("patient_id")
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        if patient_id:
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at
                FROM appointments
                WHERE patient_id = %s
                ORDER BY appointment_id DESC
                """,
                (int(patient_id),),
            )
        else:
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at
                FROM appointments
                ORDER BY appointment_id DESC
                """
            )

        rows = cursor.fetchall()
        return jsonify([serialize_appointment(r) for r in rows]), 200

    except ValueError:
        return error_response("VALIDATION_ERROR", "patient_id query param must be an integer", 400)
    except mysql.connector.Error as err:
        return error_response("DATABASE_ERROR", f"Database error: {err}", 500)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)