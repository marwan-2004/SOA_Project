import re
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request
import mysql.connector
import requests
from werkzeug.security import check_password_hash, generate_password_hash
from config import DB_CONFIG, REQUEST_TIMEOUT, SERVICE_URLS

app = Flask(__name__)


def error_response(code, message, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def serialize_patient(row):
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }


def validate_register_payload(data):
    if not isinstance(data, dict):
        return "Request body must be valid JSON"

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")

    if not isinstance(name, str) or not name.strip():
        return "Name is required and cannot be empty"

    if not isinstance(email, str) or "@" not in email.strip():
        return "Valid email containing '@' is required"

    if not isinstance(phone, str) or not re.fullmatch(r"01\d{9}", phone.strip()):
        return "Phone must be 11 digits starting with 01"

    if not isinstance(password, str) or len(password) < 6:
        return "Password must be at least 6 characters"

    return None


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "patient", "status": "UP"}), 200


@app.route("/api/patients/register", methods=["POST"])
def register_patient():
    data = request.get_json(silent=True)
    validation_error = validate_register_payload(data)
    if validation_error:
        return error_response("VALIDATION_ERROR", validation_error, 400)

    name = data["name"].strip()
    email = data["email"].strip().lower()
    phone = data["phone"].strip()
    password = data["password"]
    raw_plan = data.get("insurance_plan_code")

    plan_code = None
    if raw_plan is not None and str(raw_plan).strip() != "":
        plan_code = str(raw_plan).strip().upper()
        billing_url = f"{SERVICE_URLS['billing']}/api/billing/plans/{plan_code}"
        try:
            resp = requests.get(billing_url, timeout=REQUEST_TIMEOUT)
        except requests.RequestException:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Billing service is unavailable",
                503,
            )

        if resp.status_code == 404:
            return error_response(
                "VALIDATION_ERROR",
                f"Insurance plan '{plan_code}' does not exist",
                400,
            )
        if resp.status_code >= 500:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Billing service failed to verify insurance plan",
                503,
            )
        if resp.status_code != 200:
            return error_response(
                "VALIDATION_ERROR",
                f"Invalid insurance plan '{plan_code}'",
                400,
            )

    password_hash = generate_password_hash(password)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT patient_id FROM patients WHERE email = %s", (email,))
        if cursor.fetchone():
            return error_response(
                "EMAIL_EXISTS",
                f"Email '{email}' is already registered",
                409,
            )

        cursor.execute(
            """
            INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name, email, phone, password_hash, plan_code),
        )
        conn.commit()

        new_id = cursor.lastrowid
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (new_id,),
        )
        created = cursor.fetchone()
        return jsonify(serialize_patient(created)), 201

    except mysql.connector.IntegrityError:
        if conn:
            conn.rollback()
        return error_response(
            "EMAIL_EXISTS",
            f"Email '{email}' is already registered",
            409,
        )
    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Patient database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/patients/login", methods=["POST"])
def login_patient():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
        return error_response("VALIDATION_ERROR", "Email and password are required", 400)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, password_hash
            FROM patients
            WHERE email = %s
            """,
            (email.strip().lower(),),
        )
        patient = cursor.fetchone()

        if not patient or not check_password_hash(patient["password_hash"], password):
            return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)

        return jsonify({
            "patient_id": patient["patient_id"],
            "name": patient["name"],
        }), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Patient database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        patient = cursor.fetchone()
        if not patient:
            return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

        return jsonify(serialize_patient(patient)), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Patient database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_appointments(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        patient = cursor.fetchone()
        if not patient:
            return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

        try:
            response = requests.get(
                f"{SERVICE_URLS['appointment']}/api/appointments",
                params={"patient_id": patient_id},
                timeout=REQUEST_TIMEOUT,
            )
        except requests.RequestException:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Appointment service is unavailable",
                503,
            )

        if response.status_code == 404:
            return error_response("NOT_FOUND", "Patient appointments not found", 404)
        if response.status_code != 200:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Appointment service could not load patient appointments",
                503,
            )

        try:
            appointments = response.json()
        except ValueError:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Appointment service sent an invalid reply",
                503,
            )
        if not isinstance(appointments, list):
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Appointment service sent an invalid reply",
                503,
            )

        result = serialize_patient(patient)
        result["appointments"] = appointments
        return jsonify(result), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Patient database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def increment_visits(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        if cursor.rowcount == 0:
            return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

        conn.commit()
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        updated = cursor.fetchone()
        return jsonify(serialize_patient(updated)), 200

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Patient database is unavailable", 503)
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


@app.errorhandler(mysql.connector.Error)
def handle_database_error(exc):
    app.logger.error("Database error: %s", exc)
    return jsonify({"error": {"code": "SERVICE_UNAVAILABLE", "message": "Database is unavailable"}}), 503


@app.errorhandler(Exception)
def handle_unexpected_exception(exc):
    app.logger.exception("Unhandled error")
    return jsonify({"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error"}}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004, debug=False)