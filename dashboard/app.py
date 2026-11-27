"""Dash dashboard: which areas had the most late blight risk days, when, and the trend.

Run from the project folder:  python dashboard/app.py   then open http://127.0.0.1:8050
"""
import sys
from pathlib import Path

import duckdb
import plotly.express as px
from dash import Dash, Input, Output, dcc, html

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.settings import DB_PATH  # noqa: E402

QUERY = """
SELECT t.name AS town, t.area, d.year, d.month, f.is_hutton_day
FROM fact_town_day f
JOIN dim_town t ON t.town_key = f.town_key
JOIN dim_date d ON d.date_key = f.date_key
"""

with duckdb.connect(str(DB_PATH), read_only=True) as con:
    days = con.execute(QUERY).df()

AREAS = sorted(days["area"].unique())
last_year = int(days["year"].max())

app = Dash(__name__)
app.title = "Late blight risk in Lebanon"
app.layout = html.Div(style={"fontFamily": "sans-serif", "maxWidth": "1100px", "margin": "auto"}, children=[
    html.H2("Late blight weather risk in Lebanon's farming areas"),
    html.P("Hutton days: the day and the day before both have a minimum temperature of at "
           "least 10 °C and at least 6 hours at 90% humidity or more. "
           f"{last_year} is counted up to the last day available."),
    html.Label("Areas"),
    dcc.Dropdown(id="area", options=AREAS, value=AREAS, multi=True),
    dcc.Graph(id="trend"),
    dcc.Graph(id="months"),
])


@app.callback(Output("trend", "figure"), Output("months", "figure"), Input("area", "value"))
def update(selected_areas):
    df = days[days["area"].isin(selected_areas or AREAS)]

    per_year = df.groupby(["year", "town"], as_index=False)["is_hutton_day"].sum()
    trend = px.line(per_year, x="year", y="is_hutton_day", color="town", markers=True,
                    labels={"is_hutton_day": "Hutton days", "year": "Year", "town": "Town"},
                    title="Hutton risk days per year")

    n_years = df.groupby("town")["year"].nunique()
    per_month = df.groupby(["town", "month"], as_index=False)["is_hutton_day"].sum()
    per_month["per_year"] = per_month["is_hutton_day"] / per_month["town"].map(n_years)
    grid = per_month.pivot(index="town", columns="month", values="per_year").reindex(columns=range(1, 13))
    months = px.imshow(grid, aspect="auto", color_continuous_scale="Blues",
                       labels={"x": "Month", "y": "Town", "color": "Days per year"},
                       title="Average Hutton days per year, by month")
    months.update_xaxes(tickvals=list(range(1, 13)),
                        ticktext=["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    return trend, months


if __name__ == "__main__":
    app.run(debug=False)
