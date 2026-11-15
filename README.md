# Late blight weather risk in Lebanon

Course project for DSC 620 Data Engineering at the Lebanese American University.
Zahra El Ghourani (202506766).

## Question

Which farming areas in Lebanon had the most late blight risk days each year from 2015 to 2026, and in which months? Is the number of risk days going up?

Late blight (Phytophthora infestans) attacks potatoes and tomatoes, and both are grown widely in the Bekaa and Akkar. This pipeline counts the days when the weather favoured the disease, for about ten farming towns.

A risk day follows the Hutton Criteria: the day and the day before it both have a minimum temperature of at least 10 °C and at least 6 hours with relative humidity of 90% or more. AHDB has used this rule for blight warnings in Great Britain since 2017.

## Sources

| Source | Type | Access | Key |
|---|---|---|---|
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | API (JSON) | Hourly temperature and humidity per town | No |
| [GeoNames, Lebanon places](https://download.geonames.org/export/dump/LB.zip) | File (zipped TSV) | Town names, coordinates, governorate, population | No |

Weather data by Open-Meteo, places by GeoNames, both under CC BY 4.0.

## How it works

1. Extract: pull the raw weather JSON and the GeoNames file into `data/raw/`, untouched, with a manifest.
2. Transform: build one staging table per source, aggregate hours to days, join on the GeoNames ID and apply the Hutton rule.
3. Test: run data tests on every run and set failing rows aside in a quarantine table.
4. Load: write a star schema to DuckDB (fact: one row per town per day).
5. Serve: a Dash dashboard answers the question.

## Project layout

```
run_pipeline.py     one command: extract, transform, test, load
config/             the list of towns
src/extract/        one module per source
src/transform/      staging tables and joins
src/quality/        data tests and quarantine
src/load/           star schema and loading
dashboard/app.py    the Dash application
tests/              unit tests (pytest)
docs/               diagrams, report, slides
```

## How to run

```
git clone https://github.com/zahraghourani/lebanon-blight-pipeline.git
cd lebanon-blight-pipeline
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python run_pipeline.py
python dashboard/app.py
```

## Status

In progress. Final version due 8 December 2026 (tag v1.0).
