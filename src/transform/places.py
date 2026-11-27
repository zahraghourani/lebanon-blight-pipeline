"""Staging for GeoNames, and the town dimension."""
import logging
import zipfile

import pandas as pd

log = logging.getLogger(__name__)

COLUMNS = ["geonameid", "name", "asciiname", "alternatenames", "latitude", "longitude",
           "feature_class", "feature_code", "country_code", "cc2", "admin1_code",
           "admin2_code", "admin3_code", "admin4_code", "population", "elevation",
           "dem", "timezone", "modification_date"]


def read_places(zip_path):
    """Read LB.txt from the zip. Everything is read as text first, so codes like
    '04' keep their leading zero; types are set in stg_places."""
    with zipfile.ZipFile(zip_path) as z, z.open("LB.txt") as f:
        return pd.read_csv(f, sep="\t", header=None, names=COLUMNS, dtype=str,
                           encoding="utf-8", quoting=3, keep_default_na=False)


def stg_places(raw):
    """Populated places only, typed and cleaned."""
    df = raw[raw["feature_class"] == "P"].copy()
    df["geonameid"] = df["geonameid"].astype(int)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df["admin1_code"] = df["admin1_code"].str.strip().replace("", pd.NA)

    # GeoNames writes 0 when the population is unknown: a placeholder, not a real 0
    df["population"] = pd.to_numeric(df["population"], errors="coerce").astype("Int64")
    df["population"] = df["population"].mask(df["population"] == 0)

    before = len(df)
    df = df.drop_duplicates("geonameid")
    log.info("stg_places: %d populated places (%d duplicates removed)", len(df), before - len(df))
    return df[["geonameid", "name", "latitude", "longitude", "admin1_code", "population"]]


def build_dim_town(places, towns_config):
    """Join the documented town list to GeoNames. A left join keeps every configured
    town, so a town missing from GeoNames shows up with no coordinates (and the
    town test stops the run) instead of disappearing silently."""
    before = len(towns_config)
    dim = towns_config[["geonameid", "area"]].merge(
        places, on="geonameid", how="left", validate="one_to_one")
    log.info("dim_town join: %d configured towns -> %d rows", before, len(dim))
    assert len(dim) == before, "join changed the number of towns"
    return dim
