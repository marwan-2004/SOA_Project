from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request
import mysql.connector
import requests
from config import DB_CONFIG, REQUEST_TIMEOUT, SERVICE_URLS, CLINIC_NAME

app = Flask(__name__)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_json(service, path):
    try:
        response = requests.get(f"{SERVICE_URLS[service]}{path}", timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service is unavailable", 503)
    if response.status_code == 404:
        return None, error_response("NOT_FOUND", "Appointment or related record not found", 404)
    if response.status_code != 200:
        return None, error_response("SERVICE_UNAVAILABLE", f"{service.title()} service failed", 503)
    return response.json(), None


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "notification", "status": "UP"}), 200


@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True)
    try:
        appointment_id = int(data["appointment_id"])
        kind = data["type"]
        if appointment_id < 1 or kind not in ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"):
            raise ValueError()
    except (TypeError, KeyError, ValueError):
        return error_response("VALIDATION_ERROR", "Valid appointment_id and notification type are required", 400)

    appointment, error = get_json("appointment", f"/api/appointments/{appointment_id}")
    if error:
        return error
    patient, error = get_json("patient", f"/api/patients/{appointment['patient_id']}")
    if error:
        return error
    doctor, error = get_json("doctor", f"/api/doctors/{appointment['doctor_id']}")
    if error:
        return error
    slot, error = get_json("doctor", f"/api/slots/{appointment['slot_id']}")
    if error:
        return error

    amount = ""
    if kind == "CONFIRMED":
        invoice, error = get_json("billing", f"/api/billing/invoices/{appointment_id}")
        if error:
            return error
        amount = f" Amount due: {float(invoice['total']):.2f} EGP."
    status_word = kind.lower()
    message = (f"Dear {patient['name']}, your appointment with {doctor['name']} is {status_word} for "
               f"{slot['slot_date']} at {slot['start_time']}, room {doctor.get('room') or 'TBA'}.{amount}")
    email = f"Subject: [{CLINIC_NAME}] Appointment #{appointment_id} {status_word}. {message}"
    sms = f"{CLINIC_NAME}: Appt #{appointment_id} {status_word} {slot['slot_date']} {slot['start_time']}.{amount}"
    print(f"EMAIL TO: {patient['email']}\n{email}\n\nSMS TO: {patient['phone']} | {sms}", flush=True)

    conn = cursor = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.executemany("""INSERT INTO notification_log (appointment_id, patient_id, channel, type, message)
                              VALUES (%s, %s, %s, %s, %s)""",
                           [(appointment_id, appointment["patient_id"], "EMAIL", kind, email),
                            (appointment_id, appointment["patient_id"], "SMS", kind, sms)])
        conn.commit()
        return jsonify({"logged": 2}), 201
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return error_response("SERVICE_UNAVAILABLE", "Could not save notification log", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/notifications", methods=["GET"])
def list_notifications():
    patient_id = request.args.get("patient_id", type=int)
    if not patient_id:
        return error_response("VALIDATION_ERROR", "patient_id is required", 400)
    conn = cursor = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at
                          FROM notification_log WHERE patient_id = %s ORDER BY notification_id DESC""", (patient_id,))
        rows = cursor.fetchall()
        for row in rows:
            if row.get("sent_at"):
                row["sent_at"] = row["sent_at"].isoformat(sep=" ", timespec="seconds")
        return jsonify(rows), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Notification database is unavailable", 503)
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
    app.run(host="0.0.0.0", port=5005, debug=False)
