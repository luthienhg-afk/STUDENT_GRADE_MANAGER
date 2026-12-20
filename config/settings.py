import os
from pathlib import Path
from dotenv import load_dotenv

# Duong dan thu muc goc
BASE_DIR = Path(__file__).resolve().parent.parent

# Doc file .env
load_dotenv(BASE_DIR / ".env")

# Cau hinh MySQL
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
    "charset": "utf8mb4",
    "connection_timeout": 5
}

# Thong tin phan mem
APP_NAME = "STUDENT GRADE MANAGER"
APP_VERSION = "1.0.0"

# Duong dan thu muc
ASSETS_DIR = BASE_DIR / "assets"
EXPORTS_DIR = BASE_DIR / "exports"