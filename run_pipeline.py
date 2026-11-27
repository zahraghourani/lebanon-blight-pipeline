"""Runs the whole pipeline: extract, transform, test, load.

    python run_pipeline.py                  # full run
    python run_pipeline.py --skip-extract   # rebuild from the raw files already on disk
"""
import argparse
import csv
import logging
import sys
import time

import pandas as pd

from src.extract.geonames import extract_geonames
from src.extract.open_meteo import extract_weather
from src.load.warehouse import load_warehouse
from src.quality.checks import (DataTestError, check_daily, check_hourly,
                                check_row_count, check_towns)
from src.settings import (GEONAMES_RAW_DIR, LOG_DIR, MANIFEST_FILE, TOWNS_FILE,
                          WEATHER_RAW_DIR)
from src.transform.daily import add_hutton, aggregate_daily
from src.transform.places import build_dim_town, read_places, stg_places
from src.transform.weather import stg_weather_hourly

log = logging.getLogger("pipeline")


def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        handlers=[logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)],
    )


def write_manifest(rows):
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    log.info("manifest: %d files listed in %s", len(rows), MANIFEST_FILE.name)


def run(skip_extract=False):
    started = time.time()
    log.info("=== pipeline run started (skip_extract=%s) ===", skip_extract)
    towns_config = pd.read_csv(TOWNS_FILE)

    # 1. Extract GeoNames, then build the town dimension (the weather calls need coordinates)
    manifest = [] if skip_extract else extract_geonames()
    places = stg_places(read_places(GEONAMES_RAW_DIR / "LB.zip"))
    dim_town = build_dim_town(places, towns_config)
    test_results = check_towns(dim_town)

    # 2. Extract the weather
    if not skip_extract:
        manifest += extract_weather(dim_town)
        write_manifest(manifest)

    # 3. Transform and test
    hourly = stg_weather_hourly(WEATHER_RAW_DIR)
    hourly_ok, q_hourly, results = check_hourly(hourly)
    test_results += results

    daily = aggregate_daily(hourly_ok)
    daily_ok, q_daily, results = check_daily(daily, dim_town)
    test_results += results

    daily_ok = add_hutton(daily_ok)

    before = len(daily_ok)
    fact = daily_ok.merge(dim_town[["geonameid"]], on="geonameid", how="inner",
                          validate="many_to_one")
    log.info("fact join with dim_town: %d rows before, %d after", before, len(fact))
    assert len(fact) == before, "fact join lost or added rows"

    test_results += check_row_count(len(fact), len(q_daily), len(dim_town),
                                    daily["date"].min(), daily["date"].max())

    # 4. Load
    quarantine = pd.concat([q_hourly, q_daily], ignore_index=True)
    load_warehouse(dim_town, fact, quarantine, test_results)

    log.info("rows: %d hours extracted, %d hours quarantined, %d days built, "
             "%d days quarantined, %d days loaded",
             len(hourly), len(q_hourly), len(daily), len(q_daily), len(fact))
    log.info("=== pipeline run finished in %.1f s ===", time.time() - started)


def main():
    parser = argparse.ArgumentParser(description="Late blight weather risk pipeline")
    parser.add_argument("--skip-extract", action="store_true",
                        help="use the raw files already in data/raw/")
    args = parser.parse_args()
    setup_logging()
    try:
        run(skip_extract=args.skip_extract)
    except DataTestError as err:
        log.error("STOPPED by a data test: %s", err)
        sys.exit(1)


if __name__ == "__main__":
    main()
