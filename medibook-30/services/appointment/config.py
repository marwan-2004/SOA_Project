import os

TEAM_NUMBER = 30
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER            # 50.00
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3) # 3
LOYALTY_DISCOUNT_RATE = 0.10              # 10%

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "D@taanalyst21"),
    "database": "clinic_system",
}

SERVICE_URLS = {
    "appointment": "http://localhost:5001",
    "doctor": "http://localhost:5002",
    "billing": "http://localhost:5003",
    "patient": "http://localhost:5004",
    "notification": "http://localhost:5005",
}

REQUEST_TIMEOUT = 10