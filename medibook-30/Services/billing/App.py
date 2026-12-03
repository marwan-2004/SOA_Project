from flask import Flask, jsonify
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)


def error_response(code, message, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200


@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT plan_code, plan_name, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code.upper(),),
        )
        plan = cursor.fetchone()

        if not plan:
            return error_response(
                "NOT_FOUND",
                f"Insurance plan '{plan_code}' not found",
                404,
            )

        return jsonify({
            "plan_code": plan["plan_code"],
            "plan_name": plan["plan_name"],
            "coverage_percent": round(float(plan["coverage_percent"]), 2),
            "max_coverage": round(float(plan["max_coverage"]), 2),
        }), 200

    except mysql.connector.Error as err:
        return error_response(
            "DATABASE_ERROR",
            f"Database error: {err}",
            500,
        )
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)