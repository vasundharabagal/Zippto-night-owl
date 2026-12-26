-- STEP 1: load every column as text, so nothing changes silently
CREATE TABLE raw AS SELECT * FROM read_csv('data_raw/orders.csv', all_varchar = true);

-- STEP 2: put all times in IST and all city names in one spelling
CREATE TABLE fixed AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE WHEN created_at LIKE '%Z'                      -- 'Z' means UTC: add 5h30m
       THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS ts_ist,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai'       WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram'   WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  status, gmv::DOUBLE AS gmv, discount::DOUBLE AS discount, delivery_fee::DOUBLE AS delivery_fee,
  promo_code, promised_minutes::INT AS promised_minutes,
  TRY_CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
  is_test = 'True' AS is_test
FROM raw;

-- STEP 3: remove duplicates (after step 2, copies of an order are identical)
CREATE TABLE dedup AS SELECT DISTINCT * FROM fixed;

CREATE TABLE stores     AS SELECT * FROM read_csv('data_raw/stores.csv');
CREATE TABLE assignment AS SELECT * FROM read_csv('data_raw/experiment_assignment.csv');
CREATE TABLE rider_cost AS SELECT * FROM read_csv('data_raw/cost_rider_by_hour.csv');
CREATE TABLE cost_sheet AS SELECT * FROM read_json('data_raw/cost_sheet.json');

-- STEP 4: one row per real delivered order.
-- A refund is attached to its ORIGINAL order, because the refund row is stamped hours later.
CREATE TABLE orders_clean AS
WITH refunds AS (
  SELECT replace(order_id, '-R', '') AS order_id, -gmv AS refunded
  FROM dedup WHERE status = 'REFUNDED'
)
SELECT o.*,
  coalesce(r.refunded, 0)                AS refunded,
  hour(o.ts_ist) < 4                     AS is_night,
  o.ts_ist >= TIMESTAMP '2026-09-28'     AS since_launch,
  a.experiment_group,
  k.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee
    - c.rider_cost_per_order - k.packaging_cost_per_order AS margin_before_store
FROM dedup o
CROSS JOIN cost_sheet k
JOIN rider_cost c      ON c.hour = hour(o.ts_ist)
LEFT JOIN refunds r    USING (order_id)
LEFT JOIN assignment a USING (customer_id)
WHERE o.status = 'DELIVERED' AND NOT o.is_test;

-- Night store cost: every night-enabled store, every night since launch, even with no orders
CREATE VIEW night_store_cost AS
SELECT s.city,
  count(*) * any_value(k.night_store_cost_per_store_per_night_inr)
  * (SELECT date_diff('day', DATE '2026-09-28', max(ts_ist)::DATE) + 1 FROM orders_clean) AS cost
FROM stores s CROSS JOIN cost_sheet k
WHERE s.night_enabled
GROUP BY s.city;

-- Data quality log for the report
CREATE TABLE data_quality AS
SELECT 1 AS step, 'Raw rows in orders.csv' AS check_name, count(*) AS row_count FROM raw
UNION ALL SELECT 2, 'UTC timestamps converted to IST', count(*) FROM raw WHERE created_at LIKE '%Z'
UNION ALL SELECT 3, 'Misspelt city names fixed', count(*) FROM raw
          WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')
UNION ALL SELECT 4, 'Duplicate rows removed', (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup)
UNION ALL SELECT 5, 'Test orders removed', count(*) FROM dedup WHERE is_test
UNION ALL SELECT 6, 'Refund rows merged into their original order', count(*) FROM dedup WHERE status='REFUNDED' AND NOT is_test
UNION ALL SELECT 7, 'Cancelled orders excluded', count(*) FROM dedup WHERE status='CANCELLED' AND NOT is_test
UNION ALL SELECT 8, 'Clean delivered orders', count(*) FROM orders_clean;
