from decimal import Decimal, ROUND_HALF_UP
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request
import mysql.connector
import requests
from config import DB_CONFIG, LOYALTY_DISCOUNT_RATE, LOYALTY_THRESHOLD, BOOKING_FEE, REQUEST_TIMEOUT, SERVICE_URLS

app = Flask(__name__)
CENT = Decimal("0.01")


def error_response(code, message, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def fetch_json(url):
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None, error_response("SERVICE_UNAVAILABLE", "A required service is unavailable", 503)
    if response.status_code == 404:
        return None, error_response("NOT_FOUND", "Patient or doctor not found", 404)
    if response.status_code != 200:
        return None, error_response("SERVICE_UNAVAILABLE", "A required service failed", 503)
    try:
        return response.json(), None
    except ValueError:
        return None, error_response("SERVICE_UNAVAILABLE", "A required service sent an invalid reply", 503)


def calculate(patient_id, doctor_id):
    doctor, error = fetch_json(f"{SERVICE_URLS['doctor']}/api/doctors/{doctor_id}")
    if error:
        return None, error
    patient, error = fetch_json(f"{SERVICE_URLS['patient']}/api/patients/{patient_id}")
    if error:
        return None, error

    fee = money(doctor["consultation_fee"])
    visits = int(patient.get("completed_visits", 0))
    discount = money(fee * Decimal(str(LOYALTY_DISCOUNT_RATE))) if visits >= LOYALTY_THRESHOLD else Decimal("0.00")
    after_discount = fee - discount
    covered = Decimal("0.00")
    plan_code = patient.get("insurance_plan_code")
    if plan_code:
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT coverage_percent, max_coverage FROM insurance_plans WHERE plan_code = %s", (plan_code,))
            plan = cursor.fetchone()
        except mysql.connector.Error:
            return None, error_response("SERVICE_UNAVAILABLE", "Billing database is unavailable", 503)
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()
        if not plan:
            return None, error_response("NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404)
        covered = min(money(after_discount * Decimal(str(plan["coverage_percent"])) / Decimal("100")), money(plan["max_coverage"]))

    booking_fee = money(BOOKING_FEE)
    total = money(after_discount - covered + booking_fee)
    return {
        "patient_id": patient_id, "doctor_id": doctor_id, "consultation_fee": float(fee),
        "loyalty_discount": float(discount), "insurance_plan": plan_code,
        "insurance_covered": float(covered), "booking_fee": float(booking_fee), "total": float(total)
    }, None


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200


@app.route("/api/billing/plans", methods=["GET"])
def list_plans():
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT plan_code, plan_name, coverage_percent, max_coverage FROM insurance_plans ORDER BY plan_code")
        return jsonify([{"plan_code": r["plan_code"], "plan_name": r["plan_name"],
                         "coverage_percent": float(r["coverage_percent"]), "max_coverage": float(r["max_coverage"])}
                        for r in cursor.fetchall()]), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Billing database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT plan_code, plan_name, coverage_percent, max_coverage FROM insurance_plans WHERE plan_code = %s", (plan_code.upper(),))
        plan = cursor.fetchone()
        if not plan:
            return error_response("NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404)
        return jsonify({"plan_code": plan["plan_code"], "plan_name": plan["plan_name"],
                        "coverage_percent": float(plan["coverage_percent"]), "max_coverage": float(plan["max_coverage"])}), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Billing database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/billing/quote", methods=["POST"])
def quote():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)
    try:
        patient_id, doctor_id = int(data["patient_id"]), int(data["doctor_id"])
        if patient_id < 1 or doctor_id < 1:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return error_response("VALIDATION_ERROR", "Positive patient_id and doctor_id are required", 400)
    result, error = calculate(patient_id, doctor_id)
    return error if error else (jsonify(result), 200)


@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)
    try:
        appointment_id, patient_id, doctor_id = (int(data[key]) for key in ("appointment_id", "patient_id", "doctor_id"))
        if min(appointment_id, patient_id, doctor_id) < 1:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return error_response("VALIDATION_ERROR", "Positive appointment_id, patient_id, and doctor_id are required", 400)
    result, error = calculate(patient_id, doctor_id)
    if error:
        return error

    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""INSERT INTO invoices (appointment_id, patient_id, consultation_fee, loyalty_discount,
                       insurance_covered, booking_fee, total) VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                       (appointment_id, patient_id, result["consultation_fee"], result["loyalty_discount"],
                        result["insurance_covered"], result["booking_fee"], result["total"]))
        conn.commit()
        result.update({"invoice_id": cursor.lastrowid, "appointment_id": appointment_id, "status": "ISSUED"})
        return jsonify(result), 201
    except mysql.connector.IntegrityError:
        if conn:
            conn.rollback()
        return error_response("INVOICE_EXISTS", "This appointment already has an invoice", 409)
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return error_response("SERVICE_UNAVAILABLE", "Could not save the invoice", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/billing/invoices/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_invoice(appointment_id):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            UPDATE invoices
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'ISSUED'
            """,
            (appointment_id,),
        )
        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT status FROM invoices WHERE appointment_id = %s",
                (appointment_id,),
            )
            existing = cursor.fetchone()
            if not existing:
                return error_response("NOT_FOUND", "Invoice not found", 404)
            return error_response(
                "INVALID_STATUS",
                f"Cannot cancel invoice with status {existing['status']}",
                409,
            )
        conn.commit()

        cursor.execute("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
        row = cursor.fetchone()
        return jsonify({key: (float(value) if isinstance(value, Decimal) else value.strftime("%Y-%m-%d") if hasattr(value, "isoformat") and key == "created_at" else value) for key, value in row.items()}), 200
    except mysql.connector.Error:
        if conn:
            conn.rollback()
        return error_response("SERVICE_UNAVAILABLE", "Billing database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
        row = cursor.fetchone()
        if not row:
            return error_response("NOT_FOUND", "Invoice not found", 404)
        return jsonify({key: (float(value) if isinstance(value, Decimal) else value.strftime("%Y-%m-%d") if hasattr(value, "isoformat") and key == "created_at" else value) for key, value in row.items()}), 200
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Billing database is unavailable", 503)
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
    app.run(host="0.0.0.0", port=5003, debug=False)
