"""Star schema in DuckDB. Grain of the fact table: one town, one Beirut day.

Loading is a full refresh inside one transaction: drop, create, insert. Running it
twice gives exactly the same tables, and a failure leaves the previous tables as
they were."""
import logging

import duckdb
import pandas as pd

from src.settings import DB_PATH

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE dim_town (
    town_key     INTEGER PRIMARY KEY,      -- GeoNames id
    name         VARCHAR NOT NULL,
    area         VARCHAR NOT NULL,         -- governorate, from config/towns.csv
    admin1_code  VARCHAR,
    latitude     DOUBLE NOT NULL,
    longitude    DOUBLE NOT NULL,
    population   INTEGER                   -- NULL when GeoNames has no figure
);
CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,      -- yyyymmdd
    date         DATE NOT NULL,
    year         INTEGER NOT NULL,
    month        INTEGER NOT NULL,
    month_name   VARCHAR NOT NULL,
    season       VARCHAR NOT NULL
);
CREATE TABLE fact_town_day (
    town_key             INTEGER NOT NULL REFERENCES dim_town (town_key),
    date_key             INTEGER NOT NULL REFERENCES dim_date (date_key),
    n_hours              INTEGER NOT NULL,
    min_temp_c           DOUBLE,
    max_temp_c           DOUBLE,
    mean_rh_pct          DOUBLE,
    hours_rh90           INTEGER,
    is_hutton_qualifying BOOLEAN,
    is_hutton_day        BOOLEAN,
    PRIMARY KEY (town_key, date_key)
);
CREATE TABLE quarantine (
    source_table VARCHAR, test VARCHAR, reason VARCHAR,
    geonameid INTEGER, date DATE, time_utc VARCHAR
);
CREATE TABLE data_test_results (
    test VARCHAR, severity VARCHAR, failed_rows INTEGER, detail VARCHAR
);
"""

TABLES = ["fact_town_day", "dim_date", "dim_town", "quarantine", "data_test_results"]

SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
           6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}


def build_dim_date(dates):
    d = pd.DataFrame({"date": sorted(pd.Series(dates).unique())})
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["month"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.month_name()
    d["season"] = d["month"].map(SEASONS)
    return d


def load_warehouse(dim_town, fact, quarantine, test_results, db_path=DB_PATH):
    dim_date = build_dim_date(fact["date"])
    fact = fact.assign(date_key=fact["date"].dt.strftime("%Y%m%d").astype(int))
    tests = pd.DataFrame(test_results)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    try:
        con.execute("BEGIN TRANSACTION")
        for table in TABLES:
            con.execute(f"DROP TABLE IF EXISTS {table}")
        con.execute(SCHEMA)
        con.register("dim_town_df", dim_town)
        con.register("dim_date_df", dim_date)
        con.register("fact_df", fact)
        con.register("quarantine_df", quarantine)
        con.register("tests_df", tests)
        con.execute("""INSERT INTO dim_town SELECT geonameid, name, area, admin1_code,
                       latitude, longitude, population FROM dim_town_df""")
        con.execute("""INSERT INTO dim_date SELECT date_key, date, year, month, month_name,
                       season FROM dim_date_df""")
        con.execute("""INSERT INTO fact_town_day SELECT geonameid, date_key, n_hours,
                       min_temp_c, max_temp_c, mean_rh_pct, hours_rh90,
                       is_hutton_qualifying, is_hutton_day FROM fact_df""")
        con.execute("""INSERT INTO quarantine SELECT source_table, test, reason, geonameid,
                       date, time_utc FROM quarantine_df""")
        con.execute("""INSERT INTO data_test_results SELECT test, severity, failed_rows,
                       detail FROM tests_df""")
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
    hutton = con.execute("SELECT COUNT(*) FROM fact_town_day WHERE is_hutton_day").fetchone()[0]
    con.close()
    log.info("loaded %s; Hutton days in fact table: %d", counts, hutton)
    return counts, hutton
