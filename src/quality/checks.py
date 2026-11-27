"""Data tests that run on every pipeline run.

Each test has a severity:
- stop: the run fails, nothing is loaded;
- quarantine: failing rows are set aside in the quarantine table, with the reason;
- warn: the problem is logged and stored, the run continues.
"""
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from src.settings import LOCAL_TZ, RH_RANGE_PCT, TEMP_RANGE_C

log = logging.getLogger(__name__)


class DataTestError(Exception):
    """Raised by a test with severity 'stop'."""


def _result(test, severity, failed, detail=""):
    level = logging.INFO if failed == 0 else logging.WARNING
    log.log(level, "test %-22s %-10s failed rows: %d %s", test, severity, failed, detail)
    return {"test": test, "severity": severity, "failed_rows": int(failed), "detail": detail}


def _quarantine(rows, source_table, test, reason):
    """Rows set aside, with where they came from and why."""
    has_time = "time_utc" in rows
    return pd.DataFrame({
        "source_table": source_table,
        "test": test,
        "reason": reason,
        "geonameid": rows["geonameid"].to_numpy(),
        "date": rows["date"].to_numpy(),
        "time_utc": rows["time_utc"].dt.strftime("%Y-%m-%d %H:%M").to_numpy() if has_time else None,
    })


def expected_hours(day):
    """Hours in a Beirut calendar day: 24, or 23/25 when the clocks change.
    Computed with zoneinfo: the gap between two local midnights, measured in UTC."""
    tz = ZoneInfo(LOCAL_TZ)
    nxt = day + timedelta(days=1)
    start = datetime(day.year, day.month, day.day, tzinfo=tz)
    end = datetime(nxt.year, nxt.month, nxt.day, tzinfo=tz)
    return int((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)) / timedelta(hours=1))


# --------------------------------------------------------------------------- towns
def check_towns(dim_town):
    """stop: every configured town must exist in GeoNames and have coordinates."""
    missing = dim_town[dim_town["name"].isna() | dim_town["latitude"].isna()
                       | dim_town["longitude"].isna()]
    result = _result("town_has_coordinates", "stop", len(missing))
    if len(missing):
        raise DataTestError(f"towns without coordinates: {missing['geonameid'].tolist()}")
    return [result]


# --------------------------------------------------------------------------- hours
def check_hourly(hourly):
    """quarantine: missing values, then values outside physical limits."""
    results, quarantined = [], []

    missing = hourly["temp_c"].isna() | hourly["rh_pct"].isna()
    results.append(_result("hourly_not_null", "quarantine", missing.sum()))
    quarantined.append(_quarantine(hourly[missing], "stg_weather_hourly",
                                   "hourly_not_null", "temperature or humidity missing"))
    hourly = hourly[~missing]

    lo_t, hi_t = TEMP_RANGE_C
    lo_h, hi_h = RH_RANGE_PCT
    bad = ~hourly["temp_c"].between(lo_t, hi_t) | ~hourly["rh_pct"].between(lo_h, hi_h)
    results.append(_result("hourly_value_range", "quarantine", bad.sum()))
    quarantined.append(_quarantine(hourly[bad], "stg_weather_hourly", "hourly_value_range",
                                   f"temperature outside {lo_t}..{hi_t} C or humidity outside {lo_h}..{hi_h}%"))
    hourly = hourly[~bad]

    return hourly, pd.concat(quarantined, ignore_index=True), results


# --------------------------------------------------------------------------- days
def check_daily(daily, dim_town):
    results, quarantined = [], []

    # stop: one row per town and day
    dupes = daily.duplicated(["geonameid", "date"], keep=False)
    results.append(_result("daily_unique_key", "stop", dupes.sum()))
    if dupes.any():
        raise DataTestError("duplicate (town, day) rows after aggregation")

    # quarantine: every town in the weather data must be in dim_town (relationship)
    orphan = ~daily["geonameid"].isin(dim_town["geonameid"])
    results.append(_result("daily_town_relationship", "quarantine", orphan.sum()))
    quarantined.append(_quarantine(daily[orphan], "daily", "daily_town_relationship",
                                   "town not in config/towns.csv"))
    daily = daily[~orphan]

    # quarantine: a day must have all its hours (23 or 25 at the clock changes)
    expected = daily["date"].map(lambda d: expected_hours(d.date()))
    incomplete = daily["n_hours"] != expected
    results.append(_result("daily_complete_hours", "quarantine", incomplete.sum()))
    quarantined.append(_quarantine(daily[incomplete], "daily", "daily_complete_hours",
                                   "day does not have all its hours (edge of the period, or hours quarantined)"))
    daily = daily[~incomplete]

    return daily, pd.concat(quarantined, ignore_index=True), results


# --------------------------------------------------------------------------- volume
def check_row_count(loaded_days, quarantined_days, n_towns, first_date, last_date):
    """warn: loaded + quarantined days should equal towns x calendar days."""
    expected = n_towns * ((last_date - first_date).days + 1)
    gap = expected - (loaded_days + quarantined_days)
    return [_result("daily_row_count", "warn", abs(gap),
                    f"expected {expected}, loaded {loaded_days}, quarantined {quarantined_days}")]
