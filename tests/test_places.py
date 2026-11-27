import pandas as pd

from src.transform.places import COLUMNS, stg_places


def raw_row(**values):
    row = {c: "" for c in COLUMNS}
    row.update(geonameid="1", name="Town", latitude="33.8", longitude="35.9",
               feature_class="P", admin1_code="04", population="0")
    row.update(values)
    return row


def test_population_zero_becomes_missing():
    out = stg_places(pd.DataFrame([raw_row(population="0"), raw_row(geonameid="2", population="500")]))
    assert pd.isna(out.loc[out.geonameid == 1, "population"].iloc[0])
    assert out.loc[out.geonameid == 2, "population"].iloc[0] == 500


def test_admin1_code_keeps_leading_zero():
    out = stg_places(pd.DataFrame([raw_row(admin1_code="04")]))
    assert out["admin1_code"].iloc[0] == "04"


def test_only_populated_places_are_kept():
    out = stg_places(pd.DataFrame([raw_row(), raw_row(geonameid="2", feature_class="H")]))
    assert out["geonameid"].tolist() == [1]
