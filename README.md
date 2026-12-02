# Kenya City Weather Pipeline

An incremental ETL pipeline that extracts daily historical weather for Nairobi,
Mombasa, Kisumu, Nakuru and Eldoret from Open-Meteo, validates and transforms
the records, and loads them into PostgreSQL (Aiven) using a star schema.

## Project layout

```text
kenya_city_weather_pipeline/
├── config.py
├── extract.py
├── transform.py
├── load.py
├── pipeline.py
├── sql/
│   ├── create_tables.sql
│   └── business_questions.sql
├── logs/
├── .env.example
├── .gitignore
└── requirements.txt
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and enter the Aiven PostgreSQL connection
   details. Keep `.env` out of Git. The default SSL mode is `require`.
4. Run from the project directory:

   ```bash
   python pipeline.py
   ```

The script resolves `.env`, SQL and log paths relative to `pipeline.py`, so it
can also be started by an external scheduler from another working directory.

## Incremental window

- Initial load: 1 January 2025 through Kenya-local today minus five days.
- Later loads: watermark + one day through Kenya-local today minus five days.
- If a town has no watermark, only that town is backfilled.
- If a town has no new dates, its weather request is skipped.
- A town whose extraction fails does not have its watermark advanced.

The five-day cutoff uses the `Africa/Nairobi` timezone explicitly, regardless
of the scheduler host timezone.

## Validation and explicit implementation decisions

1. Required values are `temp_max`, `temp_min`, and `precipitation`.
   `rain` and `wind_max` may be NULL.
2. Validation order is missing required values, max below min, temperature
   outside -5 to 50 C, negative precipitation, then duplicate town/date.
   The first failure is recorded.
3. The first occurrence of a town/date is retained; later occurrences in the
   same batch are rejected.
4. Rejected records count as processed. The watermark advances to the requested
   end date only when the town's batch reconciles and its database transaction
   commits.
5. Numeric weather inputs are rounded to one decimal before `temp_avg` is
   derived. `loaded_at` is populated by PostgreSQL's default.

## Transaction and monitoring behavior

Dimensions load before the fact table. Fact data, rejected records and
watermarks are written in one transaction. Any load error rolls that transaction
back. The run-log record is written separately so a failed run can still be
recorded after the data transaction rolls back.

Logs append to `logs/pipeline.log`. A run can finish as `success`,
`partial_failure`, or `failed`.

## Business questions

Run the statements in `sql/business_questions.sql` in your PostgreSQL client.

## Scheduling

For Linux/macOS, create a cron entry using the absolute path to the project's
virtual-environment Python and `pipeline.py`. For Windows, use Task Scheduler
with the same absolute paths. The pipeline calculates its cutoff in `Africa/Nairobi` time.

Example cron entry (edit paths for your machine):

```cron
0 2 * * * /absolute/path/kenya_city_weather_pipeline/.venv/bin/python /absolute/path/kenya_city_weather_pipeline/pipeline.py
```

## Attribution

Weather data: [Open-Meteo](https://open-meteo.com/).
Geocoding data: Open-Meteo Geocoding API; the service uses GeoNames data.
Please retain attribution to [GeoNames](https://www.geonames.org/).

## Acceptance checks to perform

- First run backfills all five towns from 2025-01-01 through today minus five days.
- Same-day rerun makes no new weather requests for towns already current.
- Deleting the final seven Mombasa fact rows and setting its watermark to the
  previous retained date causes exactly seven days to be requested again.
- No fact date is later than today minus five days.
- A max-below-min test record is rejected, not loaded.
- With internet disabled, the run log records a failed/partial run with a readable
  error message.
- For each processed town: extracted = loaded + rejected.
- No password appears in source, logs or Git history.
- All three business SQL queries return results.

## Important operational note

The retry policy performs up to four attempts total (the initial attempt plus
three retries), with exponential waits of 1, 2 and 4 seconds. HTTP 400 is final;
timeouts, connection errors and HTTP 5xx are retried.
