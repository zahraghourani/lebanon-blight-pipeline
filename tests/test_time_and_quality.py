from datetime import date

import pandas as pd

from src.quality.checks import check_hourly, expected_hours


def test_normal_day_has_24_hours():
    assert expected_hours(date(2024, 7, 15)) == 24


def test_spring_clock_change_day_has_23_hours():
    # Lebanon moves to summer time on the last Sunday of March
    assert expected_hours(date(2024, 3, 31)) == 23


def test_autumn_clock_change_day_has_25_hours():
    # back to winter time at midnight between Saturday 26 and Sunday 27 October 2024
    assert expected_hours(date(2024, 10, 26)) == 25


def test_out_of_range_and_missing_hours_are_quarantined():
    hourly = pd.DataFrame({
        "geonameid": 1,
        "date": pd.Timestamp("2024-05-01"),
        "time_utc": pd.date_range("2024-05-01", periods=3, freq="h", tz="UTC"),
        "temp_c": [15.0, None, 15.0],
        "rh_pct": [50, 60, 120],
    })
    clean, quarantined, _ = check_hourly(hourly)
    assert len(clean) == 1
    assert sorted(quarantined["test"]) == ["hourly_not_null", "hourly_value_range"]
