# Late blight weather risk in Lebanon

Course project for DSC 620 Data Engineering at the Lebanese American University.
Zahra El Ghourani (202506766).

## Question

Which farming areas in Lebanon had the most late blight risk days each year from 2015 to 2026, and in which months? Is the number of risk days going up?

Late blight (Phytophthora infestans) attacks potatoes and tomatoes, and both are grown widely in the Bekaa and Akkar. The pipeline counts the days when the weather favoured the disease in ten farming towns (listed in `config/towns.csv`).

A risk day follows the Hutton Criteria: the day and the day before it both have a minimum temperature of at least 10 °C and at least 6 hours with relative humidity of 90% or more. AHDB has used this rule for blight warnings in Great Britain since 2017.

## Sources

| Source | Type | Access | Key |
|---|---|---|---|
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | API (JSON) | Hourly temperature and humidity, one request per town and year, in GMT | No |
| [GeoNames, Lebanon places](https://download.geonames.org/export/dump/LB.zip) | File (zipped TSV, UTF-8) | Town names, coordinates, governorate code, population | No |

Weather data by Open-Meteo, places by GeoNames, both under CC BY 4.0.

## How to run

Needs Python 3.11 or newer.

```
git clone https://github.com/YOUR-USERNAME/lebanon-blight-pipeline.git
cd lebanon-blight-pipeline
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python run_pipeline.py             # about 3 to 5 minutes: 121 downloads
python dashboard/app.py            # then open http://127.0.0.1:8050
python -m pytest                   # unit tests
```

`python run_pipeline.py --skip-extract` rebuilds the warehouse from the raw files already downloaded, without calling the sources again. Running the pipeline twice gives exactly the same tables.

## What a run does

1. Extract. `LB.zip` and one JSON file per town and year are saved untouched in `data/raw/`, with `data/raw/manifest.csv` (source, URL, time, records). Requests send a User-Agent, wait 1 second between calls and retry on rate limits and server errors.
2. Transform. Staging tables for places and hourly weather. Times are requested in GMT and converted to Beirut time with the time-zone database, so summer time is handled; the day is defined in Beirut time. Hours are grouped into one row per town and day, and the Hutton rule is applied.
3. Test. Data tests run on every run. Failing rows go to the `quarantine` table with the reason; results go to `data_test_results`.
4. Load. A star schema in DuckDB (`data/warehouse.duckdb`), rebuilt in one transaction.
5. Log. Everything is written to `logs/pipeline.log`, including the row counts: hours extracted and quarantined, days built, quarantined and loaded.

## Data tests

| Test | Severity | Checks |
|---|---|---|
| town_has_coordinates | stop | every town in `config/towns.csv` exists in GeoNames with coordinates |
| hourly_not_null | quarantine | temperature and humidity are present |
| hourly_value_range | quarantine | temperature in -30..55 °C, humidity in 0..100% |
| daily_unique_key | stop | one row per town and day |
| daily_town_relationship | quarantine | every weather town is in `dim_town` |
| daily_complete_hours | quarantine | a day has 24 hours (23 or 25 when the clocks change) |
| daily_row_count | warn | loaded + quarantined days = towns × days |

## Data model

Grain of the fact table: one town, one Beirut day.

- `fact_town_day`: town_key, date_key, n_hours, min_temp_c, max_temp_c, mean_rh_pct, hours_rh90, is_hutton_qualifying, is_hutton_day
- `dim_town`: town_key (GeoNames id), name, area, admin1_code, latitude, longitude, population
- `dim_date`: date_key (yyyymmdd), date, year, month, month_name, season

## Project layout

```
run_pipeline.py      one command: extract, transform, test, load
config/towns.csv     the documented list of towns
src/settings.py      paths and constants (Hutton thresholds, period, time zone)
src/extract/         http.py (retries), geonames.py, open_meteo.py
src/transform/       places.py, weather.py, daily.py (aggregation and Hutton rule)
src/quality/         checks.py (data tests and quarantine)
src/load/            warehouse.py (star schema, idempotent load)
dashboard/app.py     the Dash application
tests/               unit tests (pytest)
docs/                diagrams, report, slides
```
