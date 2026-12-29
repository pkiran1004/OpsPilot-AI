import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

PROJECT_NAME = "OpsPilot AI"
PROJECT_VERSION = "1.0.0"

DATABASE_PATH = Path(
    os.getenv("OPSPILOT_DB_PATH", "data/opspilot.db")
)

if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = BASE_DIR / DATABASE_PATH