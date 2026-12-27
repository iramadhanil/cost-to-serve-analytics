# Dashboard notes

| File | What it is |
|---|---|
| `logistics_kpi.pbix` | Power BI Desktop report, one page |
| `page1_network_overview.png` | Screenshot of that page |
| `index.html` | Web dashboard, [live here](https://iramadhanil.github.io/cost-to-serve-analytics/dashboard/) |
| `build_flat_data.py` | Builds the two tables that the report imports |
| `dax_measures.dax` | The measures in the report |
| `powerquery_etl.pq` | Alternative: Power Query steps that load the raw CSV files as a star schema. The committed report does not use it |

## Model

Two imported tables, each at its own grain:

- `orders_flat`: one row per order (96,182). Freight, sales, delivery days, on-time flag, customer state.
- `items_flat`: one row per item (109,878). Lane, category, price, freight, weight.

Order-level KPIs come from `orders_flat`. If they came from the item table, an order with five items would count five times in the on-time rate and the average delivery days.

## Filters

Delivered orders with a delivery date, delivered in 0 to 60 days. Delivery days are whole days, rounded down. This is why the report shows 11.9 days and the SQL results 12.6.
