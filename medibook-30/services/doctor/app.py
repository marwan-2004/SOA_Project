from datetime import datetime, date, timedelta
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)


def error_response(code, message, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def format_date(val):
    if isinstance(val, (datetime, date)):
        return val.isoformat()[:10]
    return str(val)


def format_time(val):
    if isinstance(val, timedelta):
        return (datetime.min + val).strftime("%H:%M")
    if isinstance(val, datetime):
        return val.strftime("%H:%M")
    return str(val)[:5]


def serialize_doctor(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": round(float(row["consultation_fee"]), 2),
        "room": row["room"],
    }


def serialize_slot(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": format_date(row["slot_date"]),
        "start_time": format_time(row["start_time"]),
        "status": row["status"],
    }


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "doctor", "status": "UP"}), 200


@app.route("/api/doctors", methods=["GET"])
def list_doctors():
    specialty = request.args.get("specialty")
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        if specialty:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                WHERE specialty = %s
                ORDER BY doctor_id
                """,
                (specialty,),
            )
        else:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                ORDER BY doctor_id
                """
            )

        rows = cursor.fetchall()
        return jsonify([serialize_doctor(r) for r in rows]), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT doctor_id, name, specialty, consultation_fee, room
            FROM doctors
            WHERE doctor_id = %s
            """,
            (doctor_id,),
        )
        row = cursor.fetchone()
        if not row:
            return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)

        return jsonify(serialize_doctor(row)), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):
    slot_date = request.args.get("date")
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doctor_id,))
        if not cursor.fetchone():
            return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)

        if slot_date:
            cursor.execute(
                """
                SELECT slot_id, doctor_id, slot_date, start_time, status
                FROM slots
                WHERE doctor_id = %s AND status = 'AVAILABLE' AND slot_date = %s
                ORDER BY slot_date ASC, start_time ASC
                """,
                (doctor_id, slot_date),
            )
        else:
            cursor.execute(
                """
                SELECT slot_id, doctor_id, slot_date, start_time, status
                FROM slots
                WHERE doctor_id = %s AND status = 'AVAILABLE'
                ORDER BY slot_date ASC, start_time ASC
                """,
                (doctor_id,),
            )

        rows = cursor.fetchall()
        return jsonify([serialize_slot(r) for r in rows]), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT slot_id, doctor_id, slot_date, start_time, status
            FROM slots
            WHERE slot_id = %s
            """,
            (slot_id,),
        )
        row = cursor.fetchone()
        if not row:
            return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)

        return jsonify(serialize_slot(row)), 200

    except mysql.connector.Error as err:
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s AND status = 'AVAILABLE'
            """,
            (slot_id,),
        )

        if cursor.rowcount == 0:
            cursor.execute("SELECT status FROM slots WHERE slot_id = %s", (slot_id,))
            existing = cursor.fetchone()
            if not existing:
                return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
            return error_response(
                "SLOT_NOT_AVAILABLE",
                f"Slot {slot_id} is already booked",
                409,
            )

        conn.commit()
        cursor.execute(
            """
            SELECT slot_id, doctor_id, slot_date, start_time, status
            FROM slots
            WHERE slot_id = %s
            """,
            (slot_id,),
        )
        updated = cursor.fetchone()
        return jsonify(serialize_slot(updated)), 200

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s AND status = 'BOOKED'
            """,
            (slot_id,),
        )

        if cursor.rowcount == 0:
            cursor.execute("SELECT status FROM slots WHERE slot_id = %s", (slot_id,))
            existing = cursor.fetchone()
            if not existing:
                return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
            return error_response(
                "INVALID_STATUS",
                f"Slot {slot_id} cannot be released from status {existing['status']}",
                409,
            )

        conn.commit()
        cursor.execute(
            """
            SELECT slot_id, doctor_id, slot_date, start_time, status
            FROM slots
            WHERE slot_id = %s
            """,
            (slot_id,),
        )
        updated = cursor.fetchone()
        return jsonify(serialize_slot(updated)), 200

    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        app.logger.error("Database error: %s", err)
        return error_response("SERVICE_UNAVAILABLE", "Doctor database is unavailable", 503)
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
    app.run(host="0.0.0.0", port=5002, debug=False)