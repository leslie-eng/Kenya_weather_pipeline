"""Open-Meteo extraction with bounded retries and per-town failure isolation."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import logging
import requests
from tenacity import (
    Retrying, retry_if_exception_type, stop_after_attempt,
    wait_exponential, before_sleep_log,
)

from config import (
    TOWNS, START_DATE, DATA_DELAY_DAYS, GEOCODING_URL, WEATHER_URL,
    TIMEZONE, DAILY_VARIABLES, REQUEST_TIMEOUT, RETRY_ATTEMPTS,
    RETRY_WAIT_MULTIPLIER,
)

logger = logging.getLogger(__name__)


class RetryableHTTPError(requests.RequestException):
    """An HTTP 5xx response that may succeed when retried."""


class TownExtractionError(RuntimeError):
    """A town-specific extraction failure."""


def get_json(url, params):
    """Return decoded JSON; retry timeouts, connection failures and HTTP 5xx.

    HTTP 4xx errors are final. The caller receives the final exception and
    decides whether the rest of the pipeline should continue.
    """
    retryer = Retrying(
        retry=retry_if_exception_type((
            requests.Timeout,
            requests.ConnectionError,
            RetryableHTTPError,
        )),
        stop=stop_after_attempt(RETRY_ATTEMPTS),
        wait=wait_exponential(multiplier=RETRY_WAIT_MULTIPLIER, min=1, max=4),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )

    def request_once():
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        if response.status_code >= 500:
            raise RetryableHTTPError(
                f"HTTP {response.status_code} from {url}: {response.text[:500]}"
            )
        if 400 <= response.status_code < 500:
            raise requests.HTTPError(
                f"HTTP {response.status_code} from {url}: {response.text[:500]}",
                response=response,
            )
        response.raise_for_status()
        return response.json()

    return retryer(request_once)


def geocode_town(town):
    """Resolve one town in Kenya and retain the fields required downstream."""
    params = {
        "name": town,
        "count": 10,
        "language": "en",
        "format": "json",
        "countryCode": "KE",
    }
    payload = get_json(GEOCODING_URL, params)
    results = payload.get("results") or []
    if not results:
        raise TownExtractionError(f"No Kenyan geocoding match found for {town}")

    # Prefer an exact case-insensitive town-name match; otherwise use first
    # Kenya-filtered result returned by the API.
    match = next(
        (item for item in results if item.get("name", "").casefold() == town.casefold()),
        results[0],
    )
    required = ("id", "name", "latitude", "longitude")
    missing = [key for key in required if match.get(key) is None]
    if missing:
        raise TownExtractionError(
            f"Geocoding result for {town} is missing: {', '.join(missing)}"
        )

    return {
        "city_id": int(match["id"]),
        "name": match["name"],
        "county": match.get("admin1"),
        "latitude": match["latitude"],
        "longitude": match["longitude"],
        "elevation": match.get("elevation"),
        "population": match.get("population"),
        "timezone": match.get("timezone"),
    }


def get_date_window(watermark, today=None):
    """Return (start, end); None means this town has no dates to fetch."""
    today = today or datetime.now(ZoneInfo(TIMEZONE)).date()
    end = today - timedelta(days=DATA_DELAY_DAYS)
    start = (
        date.fromisoformat(START_DATE)
        if watermark is None
        else watermark + timedelta(days=1)
    )
    if start > end:
        return None, None
    return start, end


def extract_weather(city, start_date, end_date):
    """Fetch one town's historical daily weather using its own coordinates."""
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": TIMEZONE,
    }
    # Do not add countryCode here; it belongs to geocoding only.
    payload = get_json(WEATHER_URL, params)
    if not isinstance(payload.get("daily"), dict) or "time" not in payload["daily"]:
        raise TownExtractionError(
            f"Weather response for {city['name']} has no daily time series"
        )
    return payload


def count_daily_rows(weather_payload):
    daily = weather_payload.get("daily") or {}
    dates = daily.get("time") or []
    return len(dates)


def extract_all(watermarks, today=None):
    """Return successful town payloads and per-town errors without aborting.

    Result keys:
      towns: city_id -> {city, weather, start_date, end_date, extracted_count}
      failures: town name -> readable error
      skipped: town name -> reason (no new dates)
    """
    output = {"towns": {}, "failures": {}, "skipped": {}}
    for town in TOWNS:
        try:
            city = geocode_town(town)
            watermark = watermarks.get(city["city_id"])
            start_date, end_date = get_date_window(watermark, today=today)
            if start_date is None:
                output["skipped"][town] = "No new dates in the requested window"
                logger.info("%s: no new dates; weather request skipped", town)
                continue

            weather = extract_weather(city, start_date, end_date)
            count = count_daily_rows(weather)
            output["towns"][city["city_id"]] = {
                "city": city,
                "weather": weather,
                "start_date": start_date,
                "end_date": end_date,
                "extracted_count": count,
            }
            logger.info(
                "%s: extracted %s daily rows (%s to %s)",
                town, count, start_date, end_date,
            )
        except Exception as exc:
            output["failures"][town] = f"{type(exc).__name__}: {exc}"
            logger.exception("%s: extraction failed; continuing with next town", town)
    return output
