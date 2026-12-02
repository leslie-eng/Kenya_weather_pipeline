CREATE TABLE IF NOT EXISTS dim_city (
    city_id BIGINT PRIMARY KEY,
    name TEXT NOT NULL,
    county TEXT,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    elevation DOUBLE PRECISION,
    population BIGINT
);

CREATE TABLE IF NOT EXISTS dim_date (
    date DATE PRIMARY KEY,
    year SMALLINT NOT NULL,
    month SMALLINT NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name VARCHAR(12) NOT NULL,
    day_of_week VARCHAR(9) NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    season VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_daily_weather (
    city_id BIGINT NOT NULL REFERENCES dim_city(city_id),
    weather_date DATE NOT NULL REFERENCES dim_date(date),
    temp_max NUMERIC(5,1) NOT NULL,
    temp_min NUMERIC(5,1) NOT NULL,
    temp_avg NUMERIC(5,1) NOT NULL,
    precipitation NUMERIC(7,1) NOT NULL,
    rain NUMERIC(7,1),
    wind_max NUMERIC(7,1),
    is_rainy_day BOOLEAN NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (city_id, weather_date)
);

CREATE TABLE IF NOT EXISTS etl_watermark (
    city_id BIGINT PRIMARY KEY REFERENCES dim_city(city_id),
    last_date_loaded DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS rejected_records (
    rejection_id BIGSERIAL PRIMARY KEY,
    run_id UUID NOT NULL,
    city_id BIGINT,
    city TEXT NOT NULL,
    weather_date DATE,
    reason TEXT NOT NULL,
    run_time TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rejected_records_run_id
    ON rejected_records(run_id);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id UUID PRIMARY KEY,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    rows_extracted INTEGER NOT NULL DEFAULT 0,
    rows_loaded INTEGER NOT NULL DEFAULT 0,
    rows_rejected INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL,
    error_message TEXT
);
