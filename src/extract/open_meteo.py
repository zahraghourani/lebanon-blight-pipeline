"""Source 1 (API): hourly temperature and humidity from the Open-Meteo archive.

Data is requested in GMT (no timezone parameter). With timezone=Asia/Beirut,
Open-Meteo applies one fixed offset to the whole request, which is an hour off in
summer. The conversion to Beirut time happens in staging instead.
"""
import json
import logging
import time
from datetime import date, datetime, timedelta, timezone

from src.extract.http import get_with_retry
from src.settings import (DATA_DELAY_DAYS, END_YEAR, START_YEAR, WEATHER_MODEL,
                          WEATHER_RAW_DIR)

log = logging.getLogger(__name__)

URL = "https://archive-api.open-meteo.com/v1/archive"
PAUSE_SECONDS = 1.0          # wait between calls, well under the free limit of 600 calls a minute


def year_ranges(today):
    """(year, start, end) for each year, stopping DATA_DELAY_DAYS before today."""
    last_day = today - timedelta(days=DATA_DELAY_DAYS)
    for year in range(START_YEAR, END_YEAR + 1):
        start, end = date(year, 1, 1), min(date(year, 12, 31), last_day)
        if start <= end:
            yield year, start, end


def extract_weather(towns, today=None):
    """One request per town and year. `towns` has geonameid, latitude, longitude.
    Each response is saved untouched as data/raw/open_meteo/<geonameid>_<year>.json.
    Returns the manifest rows."""
    today = today or date.today()
    WEATHER_RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []

    for town in towns.itertuples():
        for year, start, end in year_ranges(today):
            params = {
                "latitude": town.latitude,
                "longitude": town.longitude,
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "hourly": "temperature_2m,relative_humidity_2m",
                "models": WEATHER_MODEL,
            }
            resp = get_with_retry(URL, params=params)
            path = WEATHER_RAW_DIR / f"{town.geonameid}_{year}.json"
            path.write_bytes(resp.content)        # raw bytes, overwritten on re-run

            records = len(json.loads(resp.content)["hourly"]["time"])
            manifest.append({
                "source": "open_meteo",
                "url": resp.url,
                "file": str(path.relative_to(WEATHER_RAW_DIR.parents[1])),
                "extracted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "records": records,
            })
            log.info("Open-Meteo: town %s, %d: %d hours", town.geonameid, year, records)
            time.sleep(PAUSE_SECONDS)

    return manifest