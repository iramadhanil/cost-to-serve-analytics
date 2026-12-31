# Cost-to-Serve Analytics

[![tests](https://github.com/iramadhanil/cost-to-serve-analytics/actions/workflows/tests.yml/badge.svg)](https://github.com/iramadhanil/cost-to-serve-analytics/actions/workflows/tests.yml)

Where does freight money leak in a delivery network? Seven SQL analyses of 96,478 delivered e-commerce orders, with a Power BI report and a [live web dashboard](https://iramadhanil.github.io/cost-to-serve-analytics/dashboard/).

**Stack:** SQL (SQLite), Python, Power BI. **Data:** public [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), 2016 to 2018.

## Findings

| Question | Answer |
|---|---|
| How much does delivery cost? | R$2.20M of freight on R$13.22M of sales: **16.6%**, or R$22.79 per order |
| Where is the money? | Interstate lanes carry **75.6%** of freight and cost **76% more** per item (R$23.63 against R$13.45) |
| Do slow deliveries cost less? | No. The slowest quarter (23.8 days) averages R$28.16 an order, the fastest (4.5 days) R$16.55 |
| What do split orders cost? | Orders filled by several sellers average **2.1 times** the freight (R$46.67 against R$22.47). They are 1.3% of orders |
| How much is above benchmark? | **22.5%** of freight, R$494k of R$2.2M, sits above the median for its lane |

## What I would do with them

1. **Interstate lanes first.** Three quarters of the spend is there, and the slow lanes are also the expensive ones, so regional stock would help cost and speed together.
2. **Take the sellers furthest above their lane median to a rate review.** The largest single gap is one seller on São Paulo to São Paulo: 536 items at R$25.82 against a median of R$11.86, about R$7.5k.
3. **Check pricing and packaging for light, cheap items.** On an average electronics item freight is 68.4% of the price, on telephony 50.8%, against about 32% across all items. Weighted by sales value the same two are about 30% and 22%, so the problem is the cheap end of each category, not the whole category.

## Method

| # | Question | SQL used |
|---|---|---|
| [01](sql/01_data_quality.sql) | Can the data be trusted? | null, zero and duplicate checks |
| [02](sql/02_freight_baseline.sql) | What is the baseline, and who pays most relative to the basket? | CTEs, `NTILE` |
| [03](sql/03_cost_by_route.sql) | Which lanes drive cost? | multi-table joins, `RANK` |
| [04](sql/04_cost_by_category.sql) | Which categories have the worst freight-to-price ratio? | joins, `NTILE` |
| [05](sql/05_speed_vs_cost.sql) | Are slow deliveries cheaper? | date arithmetic, `NTILE` |
| [06](sql/06_top_cost_levers.sql) | How large is each lever? | conditional aggregates |
| [07](sql/07_seller_benchmarking.sql) | Which sellers sit above their lane's median? | medians with window functions, temp tables |

Full query results are in [results/RESULTS.md](results/RESULTS.md).

## Dashboard

![Power BI report](dashboard/page1_network_overview.png)

The one-page Power BI report is [`logistics_kpi.pbix`](dashboard/logistics_kpi.pbix); its model and measures are described in [dashboard/README.md](dashboard/README.md).

**Its KPIs differ slightly from the SQL results, on purpose.** The report leaves out orders that took more than 60 days or have no delivery date, and counts whole days:

| KPI | SQL and web dashboard | Power BI report |
|---|---|---|
| Orders | 96,478 (web: 96,468) | 96,182 |
| Freight % of sales | 16.6% | 16.6% |
| Freight per order | R$22.79 | R$22.76 |
| Average delivery days | 12.6 | 11.9 |
| On time | 91.9% | 92.2% |

The web dashboard leaves out ten orders: eight without a delivery date, and one each in September and December 2016.

## Run it

Needs Python 3.10+ and the `sqlite3` command line tool.

```bash
pip install -r requirements.txt
# download the Olist dataset from Kaggle and unzip the CSV files into data/
python load_data.py                                  # creates olist.db
for f in sql/0*.sql; do sqlite3 olist.db < "$f"; done
python dashboard/build_flat_data.py                  # tables behind the Power BI report
pytest                                               # runs every query on a tiny made-up dataset
```

## Limits

- The data shows what the customer was charged for freight, not what the carrier was paid.
- "Above the lane median" is a benchmark, not a guaranteed saving. It does not adjust for weight or size.
- Split orders also hold more items, so not all of the 2.1 times is avoidable.

## Data and licence

The data is published by Olist under CC BY-NC-SA 4.0 and is not stored here as raw files. The code is MIT licensed.

By [Ichwan Ramadhanil](https://www.linkedin.com/in/iramadhanil), Forward Deployed Engineer in manufacturing, Tokyo.
