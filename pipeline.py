"""Orchestrate the incremental Kenya city weather ETL."""
from datetime import datetime
import logging
import uuid

from config import LOG_DIR, LOG_FILE
from extract import extract_all
from transform import transform_all
from load import create_tables, get_watermarks, load_batch, write_run_log

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, mode="a", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("pipeline")


def main():
    run_id = uuid.uuid4()
    started_at = datetime.now().astimezone()
    logger.info("========== Pipeline run %s started ==========", run_id)

    extracted_total = loaded_total = rejected_total = 0
    status = "success"
    errors = []
    try:
        create_tables()
        watermarks = get_watermarks()
        extracted = extract_all(watermarks)
        transformed = transform_all(extracted, run_time=started_at)

        # Towns with extraction errors are deliberately excluded from loading
        # and retain their existing watermarks.
        errors.extend(f"{town}: {message}" for town, message in extracted["failures"].items())

        for city_id, counts in transformed["town_counts"].items():
            extracted_count = counts["extracted"]
            loaded_count = counts["loaded"]
            rejected_count = counts["rejected"]
            extracted_total += extracted_count
            loaded_total += loaded_count
            rejected_total += rejected_count

            if extracted_count != loaded_count + rejected_count:
                message = (
                    f"Reconciliation failed for {counts['town']}: "
                    f"{extracted_count} != {loaded_count} + {rejected_count}"
                )
                errors.append(message)
                logger.error(message)
                # Do not advance this town's watermark.
                transformed["town_windows"].pop(city_id, None)
            else:
                logger.info(
                    "%s reconciliation passed: extracted=%d loaded=%d rejected=%d",
                    counts["town"], extracted_count, loaded_count, rejected_count,
                )

        if transformed["town_windows"]:
            load_batch(transformed, transformed["town_windows"], run_id)

        if errors:
            status = "partial_failure" if transformed["town_windows"] else "failed"
        if not transformed["town_windows"] and not extracted["skipped"] and not extracted["towns"]:
            status = "failed"

    except Exception as exc:
        status = "failed"
        errors.append(f"{type(exc).__name__}: {exc}")
        logger.exception("Pipeline run failed")
    finally:
        ended_at = datetime.now().astimezone()
        error_message = " | ".join(errors)[:4000] if errors else None
        try:
            write_run_log(
                run_id, started_at, ended_at, extracted_total, loaded_total,
                rejected_total, status, error_message,
            )
        except Exception:
            logger.exception("Could not persist ETL run log")
        logger.info(
            "Run %s finished: status=%s extracted=%d loaded=%d rejected=%d",
            run_id, status, extracted_total, loaded_total, rejected_total,
        )
    if status == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
