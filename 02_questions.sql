-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS orders FROM orders_clean;

-- Q2: Net GMV by city since launch, ranked
SELECT city, round(sum(gmv - refunded), 2) AS net_gmv
FROM orders_clean WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3: Night orders as % of orders since launch
SELECT round(100 * avg(is_night::INT), 2) AS night_share_pct FROM orders_clean WHERE since_launch;

-- Q4: Average order value (GMV), night and day, since launch
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(avg(gmv), 2) AS aov
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q5: On-time %, night and day, since launch
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(100 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q6: Contribution margin per order, night and day, since launch
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
  round((sum(margin_before_store)
         - CASE WHEN is_night THEN (SELECT sum(cost) FROM night_store_cost) ELSE 0 END)
        / count(*), 2) AS margin_per_order
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q7: Margin per night order by city (most negative first)
SELECT o.city, round((sum(o.margin_before_store) - any_value(n.cost)) / count(*), 2) AS margin_per_night_order
FROM orders_clean o JOIN night_store_cost n USING (city)
WHERE o.since_launch AND o.is_night GROUP BY o.city ORDER BY margin_per_night_order;

-- Q8: Night repeat rate: night customers with 2 or more night orders
SELECT round(100 * avg((n >= 2)::INT), 2) AS repeat_pct
FROM (SELECT customer_id, count(*) AS n FROM orders_clean
      WHERE since_launch AND is_night GROUP BY customer_id);

-- Q9: Refunded GMV as % of GMV, night and day, since launch
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(100 * sum(refunded) / sum(gmv), 2) AS refund_rate_pct
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q10: Duplicate order rows removed
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicates_removed;

-- Q11: Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';

-- Q12: Night orders per assigned user since launch, by experiment group, with % lift
WITH users AS (SELECT experiment_group, count(*) AS users FROM assignment GROUP BY 1),
     orders AS (SELECT experiment_group, count(*) AS orders FROM orders_clean
                WHERE since_launch AND is_night GROUP BY 1),
     rate AS (SELECT experiment_group, orders, users, orders / users AS per_user
              FROM users JOIN orders USING (experiment_group))
SELECT experiment_group, orders, users, round(per_user, 4) AS night_orders_per_user,
  round(100 * (per_user / (SELECT per_user FROM rate WHERE experiment_group = 'control') - 1), 2) AS lift_pct
FROM rate ORDER BY experiment_group;
