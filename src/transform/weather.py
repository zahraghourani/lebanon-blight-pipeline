"""Staging for Open-Meteo: one row per town and hour, times converted to Beirut."""
import json
import logging

import pandas as pd

from src.settings import LOCAL_TZ

log = logging.getLogger(__name__)


def stg_weather_hourly(raw_dir):
    frames = []
    for path in sorted(raw_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("utc_offset_seconds", 0) != 0:
            raise ValueError(f"{path.name} is not in GMT")
        hours = pd.DataFrame(payload["hourly"])
        hours["geonameid"] = int(path.stem.split("_")[0])   # file name is <geonameid>_<year>
        frames.append(hours)

    df = pd.concat(frames, ignore_index=True)
    df = df.rename(columns={"temperature_2m": "temp_c", "relative_humidity_2m": "rh_pct"})
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="coerce")
    df["rh_pct"] = pd.to_numeric(df["rh_pct"], errors="coerce")

    # GMT -> Beirut with the time-zone database (handles summer time), then the
    # day is defined in Beirut time
    df["time_utc"] = pd.to_datetime(df["time"]).dt.tz_localize("UTC")
    df["time_local"] = df["time_utc"].dt.tz_convert(LOCAL_TZ)
    df["date"] = df["time_local"].dt.tz_localize(None).dt.normalize()

    before = len(df)
    df = df.drop_duplicates(["geonameid", "time_utc"])
    log.info("stg_weather_hourly: %d hours (%d duplicates removed)", len(df), before - len(df))
    return df[["geonameid", "time_utc", "time_local", "date", "temp_c", "rh_pct"]]
