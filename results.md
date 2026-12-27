# Results

## Cleaning: rows before and after

| fix | before | changed | after |
| --- | --- | --- | --- |
| Remove duplicates | 340249 | 3702 | 336547 |
| Remove test orders | 336547 | 900 | 335647 |
| Merge refund rows into orders | 335647 | 10005 | 325642 |
| Exclude cancelled | 325642 | 8661 | 316981 |



## What dirty data would have told us

| measure | without the fix | correct |
| --- | --- | --- |
| Night share of orders % (raw file) | 13.73 | 16.89 |
| Night refund rate % (using refund row time) | 3.71 | 2.72 |
| City names | 13 | 4 |



## Margin per order, night vs day

| period | orders | gmv | discount | goods_margin_22pct | delivery_fee | rider | packaging | store_cost | margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night | 29343 | 475.08 | 10.84 | 102.13 | 11.58 | 58.0 | 7.0 | 70.23 | -21.52 |
| Day | 144383 | 575.3 | 11.73 | 123.99 | 15.0 | 34.81 | 7.0 | 0.0 | 97.17 |

margin = goods margin + delivery fee - rider - packaging - store cost. Refunds are not deducted (cost sheet formula).

## Margin per order by hour band

| band | orders | gmv | discount | goods_margin_22pct | delivery_fee | rider | packaging | store_cost | margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. 00-02 | 21077 | 474.73 | 10.79 | 102.07 | 11.51 | 58.0 | 7.0 | 70.07 | -21.49 |
| 2. 02-04 | 8266 | 475.95 | 10.96 | 102.3 | 11.75 | 58.0 | 7.0 | 70.64 | -21.6 |
| 3. 06-12 | 30545 | 573.51 | 11.63 | 123.61 | 15.0 | 34.0 | 7.0 | 0.0 | 97.61 |
| 4. 12-17 | 39435 | 579.37 | 11.73 | 124.88 | 15.0 | 34.0 | 7.0 | 0.0 | 98.88 |
| 5. 17-22 | 59747 | 573.48 | 11.77 | 123.58 | 15.0 | 34.0 | 7.0 | 0.0 | 97.58 |
| 6. 22-24 | 14656 | 575.48 | 11.74 | 124.02 | 15.0 | 42.0 | 7.0 | 0.0 | 90.02 |



## Margin per order by city and hour band

| city | 1. 00-02 | 2. 02-04 | 3. 06-12 | 4. 12-17 | 5. 17-22 | 6. 22-24 |
| --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | -1.94 | -1.34 | 97.7 | 99.5 | 96.97 | 88.85 |
| Gurugram | -50.99 | -49.84 | 98.12 | 99.33 | 98.04 | 90.26 |
| Hyderabad | -52.46 | -51.35 | 96.94 | 98.11 | 97.99 | 91.37 |
| Mumbai | -9.3 | -9.7 | 97.62 | 98.39 | 97.74 | 90.41 |



## Night stores: actual vs break-even orders per night

| store_id | city | orders_per_night | breakeven_orders | profit_per_night |
| --- | --- | --- | --- | --- |
| SBEN01 | Bengaluru | 46.2 | 46.0 | 11.0 |
| SBEN03 | Bengaluru | 44.1 | 46.1 | -101.0 |
| SBEN00 | Bengaluru | 44.9 | 47.1 | -106.0 |
| SBEN02 | Bengaluru | 44.5 | 47.0 | -122.0 |
| SMUM02 | Mumbai | 41.3 | 46.5 | -260.0 |
| SMUM00 | Mumbai | 38.7 | 46.6 | -390.0 |
| SMUM01 | Mumbai | 40.1 | 48.4 | -393.0 |
| SMUM03 | Mumbai | 40.1 | 50.3 | -465.0 |
| SHYD03 | Hyderabad | 23.2 | 45.4 | -1125.0 |
| SGUR02 | Gurugram | 23.4 | 46.6 | -1147.0 |
| SHYD01 | Hyderabad | 22.6 | 46.3 | -1180.0 |
| SGUR03 | Gurugram | 23.6 | 48.6 | -1184.0 |
| SHYD02 | Hyderabad | 22.1 | 46.2 | -1197.0 |
| SGUR00 | Gurugram | 22.7 | 47.5 | -1204.0 |
| SGUR01 | Gurugram | 23.9 | 50.2 | -1204.0 |
| SHYD00 | Hyderabad | 22.5 | 47.5 | -1211.0 |

Profitable night stores: 1 of 16.

## Randomisation check

| metric | control | free | difference | 95% CI | lift | p |
| --- | --- | --- | --- | --- | --- | --- |
| Days since signup | 256.5688 | 253.6172 | -2.9516 | -5.1614 to -0.7419 | -1.15% | 0.0088 |
| Pre-launch buyers (share) | 0.8577 | 0.8682 | 0.0105 | 0.0039 to 0.0171 | 1.23% | 0.0017 |
| Pre-launch orders per user | 3.4141 | 3.4076 | -0.0065 | -0.0648 to 0.0517 | -0.19% | 0.8257 |

Users: {'control': 20902, 'free_delivery': 21098}. Sample ratio p = 0.339. City mix p = 0.492.

## Effect of free delivery since launch

| metric | control | free | difference | 95% CI | lift | p |
| --- | --- | --- | --- | --- | --- | --- |
| Night conversion (share of users) | 0.2118 | 0.2153 | 0.0035 | -0.0043 to 0.0114 | 1.67% | 0.3773 |
| Night orders per assigned user | 0.6501 | 0.7467 | 0.0966 | 0.0670 to 0.1262 | 14.85% | <0.0001 |
| Night orders per night buyer | 3.0703 | 3.4685 | 0.3982 | 0.3292 to 0.4673 | 12.97% | <0.0001 |
| Night AOV | 474.5427 | 475.5359 | 0.9932 | -4.2066 to 6.1930 | 0.21% | 0.7081 |
| Night margin per order, before store cost | 61.9853 | 37.2584 | -24.7269 | -25.8681 to -23.5857 | -39.89% | <0.0001 |
| Night margin per user, before store cost | 40.2984 | 27.8211 | -12.4774 | -14.1554 to -10.7993 | -30.96% | <0.0001 |
| Day orders per user | 3.4213 | 3.4539 | 0.0326 | -0.0260 to 0.0912 | 0.95% | 0.2752 |
| All orders per user | 4.0714 | 4.2006 | 0.1292 | 0.0635 to 0.1949 | 3.17% | 0.0001 |
| All margin per user, before store cost | 371.8357 | 364.3706 | -7.465 | -13.7720 to -1.1580 | -2.01% | 0.0203 |

Store cost is fixed whichever group a user is in, so it is left out here. 'Per night buyer' compares self-selected users.

## Novelty check: night orders per user by week

| metric | control | free | difference | 95% CI | lift | p |
| --- | --- | --- | --- | --- | --- | --- |
| Week 1 after launch | 0.0794 | 0.1084 | 0.029 | 0.0222 to 0.0358 | 36.57% | <0.0001 |
| Week 2 after launch | 0.0789 | 0.1003 | 0.0214 | 0.0149 to 0.0280 | 27.19% | <0.0001 |
| Week 3 after launch | 0.0851 | 0.0954 | 0.0103 | 0.0037 to 0.0169 | 12.05% | 0.0023 |
| Week 4 after launch | 0.079 | 0.0904 | 0.0114 | 0.0051 to 0.0177 | 14.42% | 0.0004 |
| Week 5 after launch | 0.0801 | 0.0883 | 0.0082 | 0.0019 to 0.0145 | 10.19% | 0.0112 |
| Week 6 after launch | 0.0815 | 0.0917 | 0.0102 | 0.0038 to 0.0166 | 12.51% | 0.0017 |
| Week 7 after launch | 0.0819 | 0.088 | 0.0061 | -0.0003 to 0.0125 | 7.47% | 0.0619 |
| Week 8 after launch | 0.0843 | 0.0842 | 0.0 | -0.0063 to 0.0063 | -0.03% | 0.994 |



## Novelty test: weeks 7-8 minus weeks 1-2

| metric | control | free | difference | 95% CI | p |
| --- | --- | --- | --- | --- | --- |
| Change in night orders per user | 0.0078 | -0.0365 | -0.0444 | -0.0558 to -0.0330 | <0.0001 |

A clearly negative difference means the free-delivery effect is fading.

## Robustness: night orders per user, split by pre-launch buying

| metric | control | free | difference | 95% CI | lift | p |
| --- | --- | --- | --- | --- | --- | --- |
| Bought before launch | 0.6581 | 0.7412 | 0.0831 | 0.0512 to 0.1149 | 12.62% | <0.0001 |
| Did not buy before launch | 0.602 | 0.7832 | 0.1812 | 0.1004 to 0.2619 | 30.09% | <0.0001 |

The lift appears in both halves, so the small pre-launch imbalance does not create it.

## Day orders per user: night buyers vs others

| night_buyer | pre_orders | day_orders |
| --- | --- | --- |
| No night order | 3.399 | 3.437 |
| Night buyer | 3.454 | 3.439 |

pre_orders = 8 weeks before launch, day_orders = 8 weeks after. A gap before launch means night buyers were already heavier users.

## Causal check: change in day orders, free vs control

| metric | control | free | difference | 95% CI | p |
| --- | --- | --- | --- | --- | --- |
| Day orders, after minus before | 0.0072 | 0.0464 | 0.0392 | -0.0109 to 0.0893 | 0.1252 |



## 8-week profit if one policy applied to all users (Rs)

| policy | night profit after store cost | all-day profit after store cost |
| --- | --- | --- |
| Everyone pays Rs 25 at night | -368266 | 13556298 |
| Everyone gets free night delivery | -892316 | 13242766 |

Assumes users behave like their experiment group and that riders and stores can absorb the volume.

## 8-week night profit by city under each policy (Rs)

| city | pays Rs 25 | free delivery |
| --- | --- | --- |
| Bengaluru | 75430 | -109314 |
| Gurugram | -226502 | -304977 |
| Hyderabad | -210871 | -316978 |
| Mumbai | -6086 | -161126 |
| TOTAL | -368029 | -892395 |

Each randomised group's night margin per user, scaled to all users in the city, minus night store cost.

## Stress test: 8-week night profit at Rs 25 (Rs)

| city | cost sheet formula | weeks 7-8 run rate | if refunds are also deducted |
| --- | --- | --- | --- |
| Bengaluru | 75430 | 77958 | -55433 |
| Gurugram | -226502 | -209164 | -291421 |
| Hyderabad | -210871 | -210654 | -258490 |
| Mumbai | -6086 | 21301 | -117197 |



## Orders per store per night at Rs 25: expected and needed

| city | expected | needed (cost sheet) | needed if refunds deducted |
| --- | --- | --- | --- |
| Bengaluru | 42.6 | 37.2 | 47.8 |
| Gurugram | 21.1 | 37.7 | 48.6 |
| Hyderabad | 21.5 | 36.3 | 43.1 |
| Mumbai | 36.7 | 37.1 | 47.5 |



## Speed: orders delivered within 10 minutes

| period | within_10_min_pct | avg_minutes |
| --- | --- | --- |
| Night | 28.4 | 12.51 |
| Day | 66.6 | 9.12 |


