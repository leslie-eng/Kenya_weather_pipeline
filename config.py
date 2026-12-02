"""Project configuration"""
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TOWNS = ('Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Eldoret')
START_DATE = "2025-01-01"
DATA_DELAY_DAYS = 5

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
TIMEZONE = "Africa/Nairobi"

DAILY_VARIABLES = (
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "rain_sum",
    "wind_speed_10m_max",
)

REQUEST_TIMEOUT = 10
RETRY_ATTEMPTS = 4  # initial attempt + three retries
RETRY_WAIT_MULTIPLIER = 1  # exponential waits: 1, 2, 4 seconds

LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "pipeline.log"
SQL_DIR = BASE_DIR / "sql"
CREATE_TABLES_SQL = SQL_DIR / "create_tables.sql"
BUSINESS_QUESTIONS_SQL = SQL_DIR / "business_questions.sql"

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port" : os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "sslmode": os.getenv("DB_SSLMODE", "require"),
}

if os.getenv("PGSSLROOTCERT"):
    DB_CONFIG["sslrootcert"] = os.getenv("PGSSLROOTCERT")