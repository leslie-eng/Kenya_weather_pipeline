"""PostgreSQL/Aiven schema setup and transactional UPSERT loading."""
from contextlib import closing
from pathlib import Path
import logging
import uuid
import psycopg2
from psycopg2.extras import execute_values
from psycopg2.extras import register_uuid

from config import DB_CONFIG, CREATE_TABLES_SQL

logger = logging.getLogger(__name__)


def get_connection():
    missing = [key for key in ("host", "dbname", "user", "password") if not DB_CONFIG.get(key)]
    if missing:
        raise RuntimeError(
            "Missing database configuration in .env: " + ", ".join(missing)
        )
    connection = psycopg2.connect(**DB_CONFIG)
    register_uuid(conn_or_curs=connection)
    return connection

def create_tables():
    sql = CREATE_TABLES_SQL.read_text(encoding="utf-8")
    with closing(get_connection()) as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql)
        logger.info("Database tables verified/created")


def get_watermarks():
    with closing(get_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT city_id, last_date_loaded FROM etl_watermark")
            return {city_id: last_date for city_id, last_date in cur.fetchall()}


def _upsert(cur, sql, rows):
    if rows:
        execute_values(cur, sql, rows, page_size=500)


def load_batch(data, town_windows, run_id):
    """Load dimensions, facts, rejects and watermarks in one transaction."""
    with closing(get_connection()) as conn:
        with conn:
            with conn.cursor() as cur:
                _upsert(cur, """
                    INSERT INTO dim_city
                    (city_id, name, county, latitude, longitude, elevation, population)
                    VALUES %s
                    ON CONFLICT (city_id) DO UPDATE SET
                      name=EXCLUDED.name, county=EXCLUDED.county,
                      latitude=EXCLUDED.latitude, longitude=EXCLUDED.longitude,
                      elevation=EXCLUDED.elevation, population=EXCLUDED.population
                """, [
                    (r["city_id"], r["name"], r["county"], r["latitude"],
                     r["longitude"], r["elevation"], r["population"])
                    for r in data["dim_city"]
                ])

                _upsert(cur, """
                    INSERT INTO dim_date
                    (date, year, month, month_name, day_of_week, is_weekend, season)
                    VALUES %s
                    ON CONFLICT (date) DO UPDATE SET
                      year=EXCLUDED.year, month=EXCLUDED.month,
                      month_name=EXCLUDED.month_name,
                      day_of_week=EXCLUDED.day_of_week,
                      is_weekend=EXCLUDED.is_weekend, season=EXCLUDED.season
                """, [
                    (r["date"], r["year"], r["month"], r["month_name"],
                     r["day_of_week"], r["is_weekend"], r["season"])
                    for r in data["dim_date"]
                ])

                _upsert(cur, """
                    INSERT INTO fact_daily_weather
                    (city_id, weather_date, temp_max, temp_min, temp_avg,
                     precipitation, rain, wind_max, is_rainy_day)
                    VALUES %s
                    ON CONFLICT (city_id, weather_date) DO UPDATE SET
                      temp_max=EXCLUDED.temp_max, temp_min=EXCLUDED.temp_min,
                      temp_avg=EXCLUDED.temp_avg,
                      precipitation=EXCLUDED.precipitation, rain=EXCLUDED.rain,
                      wind_max=EXCLUDED.wind_max,
                      is_rainy_day=EXCLUDED.is_rainy_day
                """, [
                    (r["city_id"], r["weather_date"], r["temp_max"], r["temp_min"],
                     r["temp_avg"], r["precipitation"], r["rain"], r["wind_max"],
                     r["is_rainy_day"])
                    for r in data["fact_daily_weather"]
                ])

                _upsert(cur, """
                    INSERT INTO rejected_records
                    (run_id, city_id, city, weather_date, reason, run_time)
                    VALUES %s
                """, [
                    (run_id, r["city_id"], r["city"], r["weather_date"],
                     r["reason"], r["run_time"])
                    for r in data["rejected_records"]
                ])

                # Rejected rows count as processed. Advance only for towns whose
                # extraction and reconciliation completed successfully.
                for city_id, last_date in town_windows.items():
                    cur.execute("""
                        INSERT INTO etl_watermark (city_id, last_date_loaded)
                        VALUES (%s, %s)
                        ON CONFLICT (city_id) DO UPDATE
                        SET last_date_loaded = GREATEST(
                            etl_watermark.last_date_loaded, EXCLUDED.last_date_loaded
                        )
                    """, (city_id, last_date))
        logger.info("Committed batch %s", run_id)


def write_run_log(run_id, started_at, ended_at, extracted, loaded, rejected,
                  status, error_message=None):
    """Write run status in its own transaction so failure logs survive rollback."""
    with closing(get_connection()) as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO etl_run_log
                    (run_id, start_time, end_time, rows_extracted, rows_loaded,
                     rows_rejected, status, error_message)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    run_id, started_at, ended_at, extracted, loaded,
                    rejected, status, error_message,
                ))
