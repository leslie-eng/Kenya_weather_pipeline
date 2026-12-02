"""Reshape API column arrays, derive measures and validate every daily record."""
from datetime import date, datetime, timedelta

WEATHER_FIELDS = {
    "temperature_2m_max": "temp_max",
    "temperature_2m_min": "temp_min",
    "precipitation_sum": "precipitation",
    "rain_sum": "rain",
    "wind_speed_10m_max": "wind_max",
}
REQUIRED_FIELDS = ("temp_max", "temp_min", "precipitation")


def _number(value):
    """Preserve JSON null as None; round numeric values to one decimal."""
    if value is None:
        return None
    return round(float(value), 1)


def reshape_weather(city_id, payload):
    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    columns = {}
    for api_name, output_name in WEATHER_FIELDS.items():
        values = daily.get(api_name)
        if values is None:
            values = [None] * len(dates)
        if len(values) != len(dates):
            raise ValueError(
                f"Weather response length mismatch: time has {len(dates)} "
                f"items but {api_name} has {len(values)}"
            )
        columns[output_name] = values

    records = []
    for index, day in enumerate(dates):
        row = {
            "city_id": city_id,
            "weather_date": date.fromisoformat(day),
        }
        for field, values in columns.items():
            row[field] = _number(values[index])
        records.append(row)
    return records


def season_for(month):
    if 3 <= month <= 5:
        return "Long rains"
    if 10 <= month <= 12:
        return "Short rains"
    return "Dry season"


def build_dim_date(start_date, end_date):
    """Build one calendar row for every date in the inclusive extraction window."""
    rows = []
    current = start_date
    while current <= end_date:
        rows.append(_date_dimension_row(current))
        current += timedelta(days=1)
    return rows


def _date_dimension_row(current):
    return {
        "date": current,
        "year": current.year,
        "month": current.month,
        "month_name": current.strftime("%B"),
        "day_of_week": current.strftime("%A"),
        "is_weekend": current.weekday() >= 5,
        "season": season_for(current.month),
    }


def validate_records(records, run_time=None):
    """First failing rule wins; keep first duplicate, reject later duplicates."""
    run_time = run_time or datetime.now().astimezone()
    clean, rejected = [], []
    seen = set()

    for record in records:
        city_id = record["city_id"]
        weather_date = record["weather_date"]
        city_name = record.get("city_name", str(city_id))
        reason = None

        # Rule order is intentional: only the first failure is recorded.
        if any(record.get(field) is None for field in REQUIRED_FIELDS):
            missing = [field for field in REQUIRED_FIELDS if record.get(field) is None]
            reason = f"Missing required value(s): {', '.join(missing)}"
        elif record["temp_max"] < record["temp_min"]:
            reason = "Maximum temperature is below minimum temperature"
        elif any(
            value < -5 or value > 50
            for value in (record["temp_max"], record["temp_min"])
        ):
            reason = "Temperature is outside the allowed range (-5 to 50 C)"
        elif record["precipitation"] < 0:
            reason = "Precipitation is negative"
        elif (city_id, weather_date) in seen:
            reason = "Duplicate town and weather date in this batch"

        key = (city_id, weather_date)
        if key not in seen:
            seen.add(key)

        if reason:
            rejected.append({
                "city": city_name,
                "weather_date": weather_date,
                "reason": reason,
                "run_time": run_time,
                "city_id": city_id,
            })
            continue

        record = dict(record)
        record["temp_avg"] = round((record["temp_max"] + record["temp_min"]) / 2, 1)
        record["is_rainy_day"] = record["precipitation"] >= 1.0
        clean.append(record)

    return clean, rejected


def transform_all(extracted, run_time=None):
    """Transform all successful town payloads and retain town-level counts."""
    result = {
        "dim_city": [],
        "dim_date": [],
        "fact_daily_weather": [],
        "rejected_records": [],
        "town_counts": {},
        "town_windows": {},
    }
    calendar_dates = set()

    for city_id, item in extracted["towns"].items():
        city = item["city"]
        city_name = city["name"]
        result["dim_city"].append({
            key: city[key]
            for key in (
                "city_id", "name", "county", "latitude", "longitude",
                "elevation", "population",
            )
        })

        raw_records = reshape_weather(city_id, item["weather"])
        for row in raw_records:
            row["city_name"] = city_name

        clean, rejected = validate_records(raw_records, run_time=run_time)
        result["fact_daily_weather"].extend(clean)
        result["rejected_records"].extend(rejected)

        # Calendar dimension covers the full successfully requested window,
        # including days whose weather record was rejected.
        start, end = item["start_date"], item["end_date"]
        current = start
        while current <= end:
            calendar_dates.add(current)
            current += timedelta(days=1)
        result["town_counts"][city_id] = {
            "town": city_name,
            "extracted": len(raw_records),
            "loaded": len(clean),
            "rejected": len(rejected),
        }
        result["town_windows"][city_id] = end

    # Construct the shared date dimension once after collecting all town windows.
    result["dim_date"] = [
        _date_dimension_row(day) for day in sorted(calendar_dates)
    ]
    return result
