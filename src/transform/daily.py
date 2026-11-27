"""Hours -> days, and the Hutton business rule."""
import pandas as pd

from src.settings import HUTTON_MIN_HOURS, HUTTON_MIN_TEMP_C, HUTTON_RH_PCT


def aggregate_daily(hourly):
    """One row per town and Beirut day."""
    hourly = hourly.assign(is_rh90=hourly["rh_pct"] >= HUTTON_RH_PCT)
    daily = hourly.groupby(["geonameid", "date"], as_index=False).agg(
        n_hours=("temp_c", "size"),
        min_temp_c=("temp_c", "min"),
        max_temp_c=("temp_c", "max"),
        mean_rh_pct=("rh_pct", "mean"),
        hours_rh90=("is_rh90", "sum"),
    )
    daily["mean_rh_pct"] = daily["mean_rh_pct"].round(1)
    return daily


def add_hutton(daily):
    """Business rule (Hutton Criteria):
    - a day 'qualifies' if min temp >= 10 C and >= 6 hours at RH >= 90%;
    - it is a Hutton day if it qualifies AND the previous calendar day of the
      same town also qualifies."""
    daily = daily.sort_values(["geonameid", "date"]).copy()
    daily["is_hutton_qualifying"] = (
        (daily["min_temp_c"] >= HUTTON_MIN_TEMP_C) & (daily["hours_rh90"] >= HUTTON_MIN_HOURS))

    by_town = daily.groupby("geonameid")
    prev_qualifies = by_town["is_hutton_qualifying"].shift(1, fill_value=False)
    prev_date = by_town["date"].shift(1)
    is_next_day = (daily["date"] - prev_date) == pd.Timedelta(days=1)

    daily["is_hutton_day"] = daily["is_hutton_qualifying"] & prev_qualifies & is_next_day
    return daily
