"""Numbers for the report, read from the warehouse.

Run from the project folder:  python scripts/summary.py
"""
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.settings import DB_PATH  # noqa: E402

PER_TOWN = """
SELECT t.name AS town, t.area,
       ROUND(SUM(f.is_hutton_day::INT) / COUNT(DISTINCT d.year), 1) AS avg_per_year,
       MIN(yearly.days) AS lowest_year_days,
       MAX(yearly.days) AS highest_year_days
FROM fact_town_day f
JOIN dim_town t USING (town_key)
JOIN dim_date d USING (date_key)
JOIN (SELECT f2.town_key, d2.year, SUM(f2.is_hutton_day::INT) AS days
      FROM fact_town_day f2 JOIN dim_date d2 USING (date_key)
      WHERE d2.year BETWEEN 2015 AND 2025 GROUP BY 1, 2) yearly
  ON yearly.town_key = f.town_key AND yearly.year = d.year
WHERE d.year BETWEEN 2015 AND 2025
GROUP BY 1, 2
ORDER BY avg_per_year DESC
"""

PER_YEAR = """
SELECT d.year, SUM(f.is_hutton_day::INT) AS hutton_days_all_towns
FROM fact_town_day f JOIN dim_date d USING (date_key)
GROUP BY 1 ORDER BY 1
"""

PER_MONTH = """
SELECT d.month, d.month_name,
       ROUND(SUM(f.is_hutton_day::INT) / 11.0 / 10, 1) AS avg_days_per_town
FROM fact_town_day f JOIN dim_date d USING (date_key)
WHERE d.year BETWEEN 2015 AND 2025
GROUP BY 1, 2 ORDER BY 1
"""

with duckdb.connect(str(DB_PATH), read_only=True) as con:
    print("Average Hutton days per year, 2015-2025 (full years)")
    print(con.sql(PER_TOWN))
    print("Hutton days per year, all ten towns (2026 runs to the last day available)")
    print(con.sql(PER_YEAR))
    print("Average Hutton days per town, by month, 2015-2025")
    print(con.sql(PER_MONTH))