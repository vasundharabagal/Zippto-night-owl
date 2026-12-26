"""Builds the small data file the dashboard reads. Run: python 04_export.py"""
import duckdb

db = duckdb.connect()
db.execute(open("01_clean.sql").read())
db.execute("""
COPY (
SELECT city, store_id AS store, dense_rank() OVER (ORDER BY customer_id) AS customer,
  date_diff('day', DATE '2026-08-03', ts_ist::DATE)//7 + 1 AS week,
  hour(ts_ist) AS hour,
  CASE WHEN hour < 2 THEN '00-02' WHEN hour < 4 THEN '02-04' WHEN hour < 12 THEN '06-12'
       WHEN hour < 17 THEN '12-17' WHEN hour < 22 THEN '17-22' ELSE '22-24' END AS band,
  experiment_group AS grp, gmv,
  delivered_minutes <= promised_minutes AS on_time,
  -- night store cost is spread over that store-night's orders
  margin_before_store - CASE WHEN is_night AND since_launch
    THEN k.night_store_cost_per_store_per_night_inr
         / count(*) OVER (PARTITION BY store_id, ts_ist::DATE, is_night)
    ELSE 0 END AS margin
FROM orders_clean CROSS JOIN cost_sheet k
) TO 'dashboard_data.parquet' (FORMAT parquet, COMPRESSION zstd)
""")
print(db.execute("SELECT count(*) FROM 'dashboard_data.parquet'").fetchone()[0], "orders exported")
