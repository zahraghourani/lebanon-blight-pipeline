import pandas as pd

from src.transform.daily import add_hutton, aggregate_daily


def days(rows):
    df = pd.DataFrame(rows, columns=["geonameid", "date", "min_temp_c", "hours_rh90"])
    df["date"] = pd.to_datetime(df["date"])
    return df


def test_two_consecutive_qualifying_days_make_one_hutton_day():
    out = add_hutton(days([(1, "2024-05-01", 12, 8), (1, "2024-05-02", 11, 6)]))
    assert out["is_hutton_day"].tolist() == [False, True]


def test_thresholds_are_inclusive():
    # exactly 10 C and exactly 6 hours still qualify
    out = add_hutton(days([(1, "2024-05-01", 10.0, 6), (1, "2024-05-02", 10.0, 6)]))
    assert out["is_hutton_qualifying"].all()


def test_gap_between_days_breaks_the_rule():
    # 2 May is missing (quarantined), so 3 May has no qualifying day before it
    out = add_hutton(days([(1, "2024-05-01", 12, 8), (1, "2024-05-03", 12, 8)]))
    assert not out["is_hutton_day"].any()


def test_previous_day_of_another_town_does_not_count():
    out = add_hutton(days([(1, "2024-05-01", 12, 8), (2, "2024-05-02", 12, 8)]))
    assert not out["is_hutton_day"].any()


def test_hours_at_90_percent_are_counted():
    hourly = pd.DataFrame({"geonameid": 1, "date": pd.Timestamp("2024-05-01"),
                           "temp_c": [10.0, 11.0, 12.0], "rh_pct": [89, 90, 100]})
    daily = aggregate_daily(hourly)
    assert daily.loc[0, "hours_rh90"] == 2
    assert daily.loc[0, "min_temp_c"] == 10.0
