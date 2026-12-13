import os

TEAM_NUMBER = 30
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER            # 50.00
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3) # 3
LOYALTY_DISCOUNT_RATE = 0.10              # 10%

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": "clinic_system",
    "connection_timeout": 3,
}

SERVICE_URLS = {
    "appointment": "http://127.0.0.1:5001",
    "doctor": "http://127.0.0.1:5002",
    "billing": "http://127.0.0.1:5003",
    "patient": "http://127.0.0.1:5004",
    "notification": "http://127.0.0.1:5005",
}

REQUEST_TIMEOUT = 3