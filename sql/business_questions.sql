-- 1. Wettest town per month (based on total precipitation).
WITH monthly_totals AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        c.name AS town,
        SUM(f.precipitation) AS total_precipitation_mm,
        RANK() OVER (
            PARTITION BY d.year, d.month
            ORDER BY SUM(f.precipitation) DESC
        ) AS wettest_rank
    FROM fact_daily_weather f
    JOIN dim_city c ON c.city_id = f.city_id
    JOIN dim_date d ON d.date = f.weather_date
    GROUP BY d.year, d.month, d.month_name, c.name
)
SELECT year, month, month_name, town, total_precipitation_mm
FROM monthly_totals
WHERE wettest_rank = 1
ORDER BY year, month;

-- 2. Rainy days per town per season.
SELECT
    c.name AS town,
    d.year,
    d.season,
    COUNT(*) FILTER (WHERE f.is_rainy_day) AS rainy_days
FROM fact_daily_weather f
JOIN dim_city c ON c.city_id = f.city_id
JOIN dim_date d ON d.date = f.weather_date
GROUP BY c.name, d.year, d.season
ORDER BY d.year, c.name, d.season;

-- 3. Hottest and coldest day per town.
WITH ranked_days AS (
    SELECT
        c.name AS town,
        f.weather_date,
        f.temp_max,
        f.temp_min,
        RANK() OVER (PARTITION BY c.city_id ORDER BY f.temp_max DESC) AS hottest_rank,
        RANK() OVER (PARTITION BY c.city_id ORDER BY f.temp_min ASC) AS coldest_rank
    FROM fact_daily_weather f
    JOIN dim_city c ON c.city_id = f.city_id
)
SELECT town, weather_date, temp_max, temp_min,
       CASE
         WHEN hottest_rank = 1 AND coldest_rank = 1 THEN 'Hottest and coldest'
         WHEN hottest_rank = 1 THEN 'Hottest'
         WHEN coldest_rank = 1 THEN 'Coldest'
       END AS record_type
FROM ranked_days
WHERE hottest_rank = 1 OR coldest_rank = 1
ORDER BY town, weather_date;
