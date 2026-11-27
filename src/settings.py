"""Paths and constants shared by every step of the pipeline."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
WEATHER_RAW_DIR = RAW_DIR / "open_meteo"
GEONAMES_RAW_DIR = RAW_DIR / "geonames"
MANIFEST_FILE = RAW_DIR / "manifest.csv"
TOWNS_FILE = ROOT / "config" / "towns.csv"
DB_PATH = ROOT / os.getenv("DUCKDB_PATH", "data/warehouse.duckdb")
LOG_DIR = ROOT / "logs"

# Period covered. Open-Meteo's archive is about 5 days behind, so we stop 6 days before today.
START_YEAR = 2015
END_YEAR = 2026
DATA_DELAY_DAYS = 6

# One weather model for the whole period. The default "best_match" mixes ERA5,
# ERA5-Land and ECMWF IFS (available from 2017), which puts a step in the series at 2017.
WEATHER_MODEL = "era5_land"

LOCAL_TZ = "Asia/Beirut"
USER_AGENT = "DSC620 student project, LAU (Zahra El Ghourani)"

# Hutton Criteria (AHDB, 2017): two consecutive days, each with a minimum
# temperature of at least 10 C and at least 6 hours with relative humidity >= 90%.
HUTTON_MIN_TEMP_C = 10.0
HUTTON_RH_PCT = 90
HUTTON_MIN_HOURS = 6

# Physical limits used by the range test.
TEMP_RANGE_C = (-30.0, 55.0)
RH_RANGE_PCT = (0, 100)