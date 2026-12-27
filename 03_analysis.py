"""Cleaning impact (M1), unit economics (M2), experiment (M4), day-order bonus. Run: python 03_analysis.py"""
import duckdb
import numpy as np
import pandas as pd
from math import erfc, sqrt
from scipy import stats

db = duckdb.connect()
db.execute(open("01_clean.sql").read())
q = lambda sql: db.execute(sql).df()
out = []

def show(title, df, note=""):
    rows = [list(df.columns), ["---"] * df.shape[1]] + df.astype(object).values.tolist()
    table = "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in rows)
    out.append(f"## {title}\n\n{table}\n\n{note}")

# ---------- M1: cleaning, before and after ----------
n = dict(db.execute("SELECT step, row_count FROM data_quality").fetchall())
left, rows = n[1], []
for step, name in [(4, "Remove duplicates"), (5, "Remove test orders"),
                   (6, "Merge refund rows into orders"), (7, "Exclude cancelled")]:
    rows.append([name, left, n[step], left - n[step]])
    left -= n[step]
show("Cleaning: rows before and after", pd.DataFrame(rows, columns=["fix", "before", "changed", "after"]))

raw_share = q("""SELECT round(100*avg((hour(t)<4)::INT),2) FROM
  (SELECT replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP t FROM raw WHERE status='DELIVERED')
  WHERE t >= '2026-09-28'""").iat[0, 0]
good_share = q("SELECT round(100*avg(is_night::INT),2) FROM orders_clean WHERE since_launch").iat[0, 0]
bad_refund = q("""SELECT round(100 * -sum(gmv) / (SELECT sum(gmv) FROM orders_clean WHERE since_launch AND is_night), 2)
  FROM dedup WHERE status='REFUNDED' AND ts_ist >= '2026-09-28' AND hour(ts_ist) < 4""").iat[0, 0]
good_refund = q("SELECT round(100*sum(refunded)/sum(gmv),2) FROM orders_clean WHERE since_launch AND is_night").iat[0, 0]
show("What dirty data would have told us", pd.DataFrame([
    ["Night share of orders % (raw file)", raw_share, good_share],
    ["Night refund rate % (using refund row time)", bad_refund, good_refund],
    ["City names", q("SELECT count(DISTINCT city) FROM raw").iat[0, 0], 4]],
    columns=["measure", "without the fix", "correct"], dtype=object))

# ---------- M2: unit economics since launch ----------
db.execute("""
CREATE TABLE econ AS
SELECT o.*, c.rider_cost_per_order AS rider, k.packaging_cost_per_order AS packaging,
  k.gross_margin_on_goods*(o.gmv-o.discount) AS goods_margin,
  CASE WHEN o.is_night THEN k.night_store_cost_per_store_per_night_inr
       / count(*) OVER (PARTITION BY o.store_id, o.ts_ist::DATE, o.is_night) ELSE 0 END AS store_cost,
  CASE WHEN hour(ts_ist) < 2 THEN '1. 00-02' WHEN hour(ts_ist) < 4 THEN '2. 02-04'
       WHEN hour(ts_ist) < 12 THEN '3. 06-12' WHEN hour(ts_ist) < 17 THEN '4. 12-17'
       WHEN hour(ts_ist) < 22 THEN '5. 17-22' ELSE '6. 22-24' END AS band
FROM orders_clean o CROSS JOIN cost_sheet k JOIN rider_cost c ON c.hour = hour(o.ts_ist)
WHERE o.since_launch""")

cols = """count(*) AS orders, round(avg(gmv),2) AS gmv, round(avg(discount),2) AS discount,
  round(avg(goods_margin),2) AS goods_margin_22pct, round(avg(delivery_fee),2) AS delivery_fee,
  round(avg(rider),2) AS rider, round(avg(packaging),2) AS packaging, round(avg(store_cost),2) AS store_cost,
  round(avg(margin_before_store - store_cost),2) AS margin"""
show("Margin per order, night vs day", q(f"SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period, {cols} FROM econ GROUP BY 1 ORDER BY 1 DESC"),
     "margin = goods margin + delivery fee - rider - packaging - store cost. Refunds are not deducted (cost sheet formula).")
show("Margin per order by hour band", q(f"SELECT band, {cols} FROM econ GROUP BY 1 ORDER BY 1"))
piv = q("SELECT city, band, round(avg(margin_before_store - store_cost),2) m FROM econ GROUP BY 1,2")
show("Margin per order by city and hour band", piv.pivot(index="city", columns="band", values="m").reset_index())
stores = q("""SELECT store_id, city, round(count(*)/56, 1) AS orders_per_night,
  round(2300/avg(margin_before_store), 1) AS breakeven_orders,
  round(sum(margin_before_store)/56 - 2300) AS profit_per_night
  FROM econ WHERE is_night GROUP BY 1,2 ORDER BY profit_per_night DESC""")
show("Night stores: actual vs break-even orders per night", stores,
     f"Profitable night stores: {(stores.profit_per_night > 0).sum()} of {len(stores)}.")

# ---------- M4: experiment (the unit is the user, because users were randomised) ----------
u = q("""SELECT a.customer_id, a.experiment_group AS grp, c.city,
  date_diff('day', c.signup_date, DATE '2026-09-28') AS signup_age,
  count(*) FILTER (WHERE NOT since_launch) AS pre_orders,
  count(*) FILTER (WHERE since_launch AND is_night) AS night_orders,
  count(*) FILTER (WHERE since_launch AND NOT is_night) AS day_orders,
  coalesce(sum(gmv) FILTER (WHERE since_launch AND is_night),0) AS night_gmv,
  coalesce(sum(margin_before_store) FILTER (WHERE since_launch AND is_night),0) AS night_margin,
  coalesce(sum(margin_before_store) FILTER (WHERE since_launch),0) AS total_margin
  FROM assignment a JOIN read_csv('data_raw/customers.csv') c USING (customer_id)
  LEFT JOIN orders_clean o USING (customer_id) GROUP BY ALL""")
u["one"] = 1
u["night_buyer"] = (u.night_orders > 0).astype(int)
u["pre_buyer"] = (u.pre_orders > 0).astype(int)
u["total_orders"] = u.day_orders + u.night_orders

def compare(num, den="one", data=u):
    """sum(num)/sum(den) per group, free minus control, 95% CI and p-value (delta method)."""
    res = {}
    for g, d in data.groupby("grp"):
        x, y = d[num].to_numpy(float), d[den].to_numpy(float)
        r = x.sum() / y.sum()
        res[g] = (r, np.var(x - r * y, ddof=1) / (len(d) * y.mean() ** 2))
    (c, vc), (f, vf) = res["control"], res["free_delivery"]
    diff, se = f - c, sqrt(vc + vf)
    p = erfc(abs(diff / se) / sqrt(2))
    return [round(c, 4), round(f, 4), round(diff, 4) + 0.0, f"{diff-1.96*se:.4f} to {diff+1.96*se:.4f}",
            f"{100*diff/c:.2f}%", "<0.0001" if p < 0.0001 else round(p, 4)]

heads = ["metric", "control", "free", "difference", "95% CI", "lift", "p"]
def metrics(spec):
    return pd.DataFrame([[label] + compare(*args) for label, *args in spec], columns=heads)

counts = u.grp.value_counts().sort_index()
show("Randomisation check", metrics([
    ["Days since signup", "signup_age"],
    ["Pre-launch buyers (share)", "pre_buyer"],
    ["Pre-launch orders per user", "pre_orders"]]),
    f"Users: {counts.to_dict()}. Sample ratio p = {stats.chisquare(counts).pvalue:.3f}. "
    f"City mix p = {stats.chi2_contingency(pd.crosstab(u.city, u.grp))[1]:.3f}.")
show("Effect of free delivery since launch", metrics([
    ["Night conversion (share of users)", "night_buyer"],
    ["Night orders per assigned user", "night_orders"],
    ["Night orders per night buyer", "night_orders", "night_buyer"],
    ["Night AOV", "night_gmv", "night_orders"],
    ["Night margin per order, before store cost", "night_margin", "night_orders"],
    ["Night margin per user, before store cost", "night_margin"],
    ["Day orders per user", "day_orders"],
    ["All orders per user", "total_orders"],
    ["All margin per user, before store cost", "total_margin"]]),
    "Store cost is fixed whichever group a user is in, so it is left out here. 'Per night buyer' compares self-selected users.")

wk = q("""SELECT customer_id, date_diff('day', DATE '2026-09-28', ts_ist::DATE)//7 + 1 AS week, count(*) n
  FROM orders_clean WHERE since_launch AND is_night GROUP BY 1,2""")
wk = wk.pivot(index="customer_id", columns="week", values="n")
w = u[["customer_id", "grp", "one"]].join(wk, on="customer_id").fillna({k: 0 for k in range(1, 9)})
weekly = metrics([[f"Week {k} after launch", k, "one", w] for k in range(1, 9)])
w["fade"] = w[7] + w[8] - w[1] - w[2]
show("Novelty check: night orders per user by week", weekly)
show("Novelty test: weeks 7-8 minus weeks 1-2", metrics([["Change in night orders per user", "fade", "one", w]]).drop(columns="lift"),
     "A clearly negative difference means the free-delivery effect is fading.")

show("Robustness: night orders per user, split by pre-launch buying",
     metrics([["Bought before launch", "night_orders", "one", u[u.pre_buyer == 1]],
              ["Did not buy before launch", "night_orders", "one", u[u.pre_buyer == 0]]]),
     "The lift appears in both halves, so the small pre-launch imbalance does not create it.")

# ---------- Bonus: do night users order more in the day too? ----------
b = u.groupby("night_buyer")[["pre_orders", "day_orders"]].mean().round(3).reset_index()
b["night_buyer"] = b.night_buyer.map({0: "No night order", 1: "Night buyer"})
show("Day orders per user: night buyers vs others", b,
     "pre_orders = 8 weeks before launch, day_orders = 8 weeks after. A gap before launch means night buyers were already heavier users.")
u["change"] = u.day_orders - u.pre_orders
show("Causal check: change in day orders, free vs control", metrics([["Day orders, after minus before", "change"]]).drop(columns="lift"))

# ---------- Which fee? Scale each randomised group to all users ----------
store_total = db.execute("SELECT sum(cost) FROM night_store_cost").fetchone()[0]
per = u.groupby("grp")[["night_margin", "total_margin"]].mean()
sc = [[name, round(per.night_margin[g] * len(u) - store_total), round(per.total_margin[g] * len(u) - store_total)]
      for g, name in [("control", "Everyone pays Rs 25 at night"), ("free_delivery", "Everyone gets free night delivery")]]
show("8-week profit if one policy applied to all users (Rs)",
     pd.DataFrame(sc, columns=["policy", "night profit after store cost", "all-day profit after store cost"]),
     "Assumes users behave like their experiment group and that riders and stores can absorb the volume.")

by_city = u.groupby(["city", "grp"]).night_margin.mean().unstack()
users = u.city.value_counts()
cost = q("SELECT city, cost FROM night_store_cost").set_index("city").cost
t = pd.DataFrame({"pays Rs 25": by_city.control * users - cost,
                  "free delivery": by_city.free_delivery * users - cost}).round().astype(int)
t.loc["TOTAL"] = t.sum()
show("8-week night profit by city under each policy (Rs)", t.rename_axis("city").reset_index(),
     "Each randomised group's night margin per user, scaled to all users in the city, minus night store cost.")

# ---------- Stress tests on the recommendation ----------
late = q("""SELECT c.city, a.experiment_group AS grp, sum(o.margin_before_store)*4 AS m
  FROM orders_clean o JOIN assignment a USING (customer_id)
  JOIN read_csv('data_raw/customers.csv') c ON c.customer_id = o.customer_id
  WHERE o.is_night AND o.ts_ist >= '2026-11-09' GROUP BY ALL""").set_index(["city", "grp"]).m
size = u.groupby(["city", "grp"]).size()
ref = q("""SELECT customer_id, sum(refunded) AS refunded FROM orders_clean
  WHERE since_launch AND is_night GROUP BY 1""").set_index("customer_id").refunded
per_ref = u.assign(r=u.customer_id.map(ref).fillna(0)).groupby(["city", "grp"]).r.mean()
paid = [[c,
         round(by_city.control[c] * users[c] - cost[c]),
         round(late[c, "control"] / size[c, "control"] * users[c] - cost[c]),
         round((by_city.control[c] - per_ref[c, "control"]) * users[c] - cost[c])] for c in cost.index.sort_values()]
show("Stress test: 8-week night profit at Rs 25 (Rs)",
     pd.DataFrame(paid, columns=["city", "cost sheet formula", "weeks 7-8 run rate", "if refunds are also deducted"]))
stores_per_city = q("SELECT city, count(*) AS n FROM stores WHERE night_enabled GROUP BY 1").set_index("city").n
orders_pu = u.groupby(["city", "grp"]).night_orders.mean()
margin_pu = u.groupby(["city", "grp"]).night_margin.mean()
target = [[c,
           round(orders_pu[c, "control"] * users[c] / stores_per_city[c] / 56, 1),
           round(2300 / (margin_pu[c, "control"] / orders_pu[c, "control"]), 1),
           round(2300 / ((margin_pu[c, "control"] - per_ref[c, "control"]) / orders_pu[c, "control"]), 1)]
          for c in cost.index.sort_values()]
show("Orders per store per night at Rs 25: expected and needed",
     pd.DataFrame(target, columns=["city", "expected", "needed (cost sheet)", "needed if refunds deducted"]))
show("Speed: orders delivered within 10 minutes", q("""SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
  round(100*avg((delivered_minutes<=10)::INT),1) AS within_10_min_pct, round(avg(delivered_minutes),2) AS avg_minutes
  FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC"""))

open("results.md", "w").write("# Results\n\n" + "\n\n".join(out) + "\n")
print("\n\n".join(out))
