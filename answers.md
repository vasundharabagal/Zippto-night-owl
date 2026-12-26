# Data quality

| step | check_name | row_count |
| --- | --- | --- |
| 1 | Raw rows in orders.csv | 340249 |
| 2 | UTC timestamps converted to IST | 102224 |
| 3 | Misspelt city names fixed | 102359 |
| 4 | Duplicate rows removed | 3702 |
| 5 | Test orders removed | 900 |
| 6 | Refund rows merged into their original order | 10005 |
| 7 | Cancelled orders excluded | 8661 |
| 8 | Clean delivered orders | 316981 |

# The 12 questions

## Q1: Delivered orders after cleaning (all 16 weeks)

| orders |
| --- |
| 316981 |

```sql
SELECT count(*) AS orders FROM orders_clean;
```

## Q2: Net GMV by city since launch, ranked

| city | net_gmv |
| --- | --- |
| Bengaluru | 32123771.74 |
| Mumbai | 29164027.49 |
| Gurugram | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, round(sum(gmv - refunded), 2) AS net_gmv
FROM orders_clean WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3: Night orders as % of orders since launch

| night_share_pct |
| --- |
| 16.89 |

```sql
SELECT round(100 * avg(is_night::INT), 2) AS night_share_pct FROM orders_clean WHERE since_launch;
```

## Q4: Average order value (GMV), night and day, since launch

| period | aov |
| --- | --- |
| Night | 475.08 |
| Day | 575.3 |

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(avg(gmv), 2) AS aov
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

## Q5: On-time %, night and day, since launch

| period | on_time_pct |
| --- | --- |
| Night | 80.31 |
| Day | 66.58 |

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(100 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

## Q6: Contribution margin per order, night and day, since launch

| period | margin_per_order |
| --- | --- |
| Night | -21.52 |
| Day | 97.17 |

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
  round((sum(margin_before_store)
         - CASE WHEN is_night THEN (SELECT sum(cost) FROM night_store_cost) ELSE 0 END)
        / count(*), 2) AS margin_per_order
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

## Q7: Margin per night order by city (most negative first)

| city | margin_per_night_order |
| --- | --- |
| Hyderabad | -52.14 |
| Gurugram | -50.65 |
| Mumbai | -9.41 |
| Bengaluru | -1.77 |

```sql
SELECT o.city, round((sum(o.margin_before_store) - any_value(n.cost)) / count(*), 2) AS margin_per_night_order
FROM orders_clean o JOIN night_store_cost n USING (city)
WHERE o.since_launch AND o.is_night GROUP BY o.city ORDER BY margin_per_night_order;
```

## Q8: Night repeat rate: night customers with 2 or more night orders

| repeat_pct |
| --- |
| 85.72 |

```sql
SELECT round(100 * avg((n >= 2)::INT), 2) AS repeat_pct
FROM (SELECT customer_id, count(*) AS n FROM orders_clean
      WHERE since_launch AND is_night GROUP BY customer_id);
```

## Q9: Refunded GMV as % of GMV, night and day, since launch

| period | refund_rate_pct |
| --- | --- |
| Night | 2.72 |
| Day | 1.81 |

```sql
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, round(100 * sum(refunded) / sum(gmv), 2) AS refund_rate_pct
FROM orders_clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

## Q10: Duplicate order rows removed

| duplicates_removed |
| --- |
| 3702 |

```sql
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicates_removed;
```

## Q11: Raw rows stamped in UTC

| utc_rows |
| --- |
| 102224 |

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12: Night orders per assigned user since launch, by experiment group, with % lift

| experiment_group | orders | users | night_orders_per_user | lift_pct |
| --- | --- | --- | --- | --- |
| control | 13589 | 20902 | 0.6501 | 0.0 |
| free_delivery | 15754 | 21098 | 0.7467 | 14.85 |

```sql
WITH users AS (SELECT experiment_group, count(*) AS users FROM assignment GROUP BY 1),
     orders AS (SELECT experiment_group, count(*) AS orders FROM orders_clean
                WHERE since_launch AND is_night GROUP BY 1),
     rate AS (SELECT experiment_group, orders, users, orders / users AS per_user
              FROM users JOIN orders USING (experiment_group))
SELECT experiment_group, orders, users, round(per_user, 4) AS night_orders_per_user,
  round(100 * (per_user / (SELECT per_user FROM rate WHERE experiment_group = 'control') - 1), 2) AS lift_pct
FROM rate ORDER BY experiment_group;
```
