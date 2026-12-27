"""Build the two flat tables that the Power BI report (logistics_kpi.pbix) imports.

Reads the raw Olist CSV files from data/ and writes dashboard/pbix_data/:
  orders_flat.csv  one row per order, so delivery KPIs are not inflated by orders with several items
  items_flat.csv   one row per order item, for lanes and categories
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
MAX_DELIVERY_DAYS = 60  # longer deliveries are left out of the report

ORDER_COLUMNS = [
    *("order_id", "purchase_date", "year_month", "gmv", "freight"),
    *("delivery_days", "is_on_time", "customer_state", "seller_state"),
]
ITEM_COLUMNS = [
    *("order_id", "seller_state", "customer_state", "lane", "is_interstate"),
    *("category", "price", "freight_value", "product_weight_g"),
]


def delivered_orders(data: Path) -> pd.DataFrame:
    """Delivered orders with their delivery time in whole days."""
    dates = ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]
    orders = pd.read_csv(data / "olist_orders_dataset.csv", parse_dates=dates)
    purchased, delivered, promised = (orders[c] for c in dates)
    orders["delivery_days"] = (delivered - purchased).dt.days
    orders["is_on_time"] = (delivered <= promised).astype(int)
    keep = (orders["order_status"] == "delivered") & orders["delivery_days"].between(0, MAX_DELIVERY_DAYS)
    kept = orders.loc[keep, ["order_id", "customer_id", "order_purchase_timestamp", "delivery_days", "is_on_time"]]
    return kept.astype({"delivery_days": int})


def build_items(data: Path) -> pd.DataFrame:
    """Order items joined with customer, seller and product."""

    def read(name: str, *columns: str) -> pd.DataFrame:
        return pd.read_csv(data / name)[list(columns)]

    items = (
        pd.read_csv(data / "olist_order_items_dataset.csv")
        .merge(delivered_orders(data), on="order_id")
        .merge(read("olist_customers_dataset.csv", "customer_id", "customer_state"), on="customer_id", how="left")
        .merge(read("olist_sellers_dataset.csv", "seller_id", "seller_state"), on="seller_id", how="left")
        .merge(
            read("olist_products_dataset.csv", "product_id", "product_category_name", "product_weight_g"),
            on="product_id",
            how="left",
        )
        .merge(pd.read_csv(data / "product_category_name_translation.csv"), on="product_category_name", how="left")
    )
    english, original = items["product_category_name_english"], items["product_category_name"]
    items["category"] = english.fillna(original).fillna("unknown")
    items["lane"] = items["seller_state"].astype(str) + " -> " + items["customer_state"].astype(str)
    items["is_interstate"] = (items["seller_state"] != items["customer_state"]).astype(int)
    return items


def build_orders(items: pd.DataFrame) -> pd.DataFrame:
    """One row per order. A split order gets the state that ships most of its items."""
    orders = (
        items.groupby("order_id")
        .agg(
            gmv=("price", "sum"),
            freight=("freight_value", "sum"),
            purchase=("order_purchase_timestamp", "first"),
            delivery_days=("delivery_days", "first"),
            is_on_time=("is_on_time", "first"),
            customer_state=("customer_state", "first"),
            seller_state=("seller_state", lambda s: s.mode().iat[0] if s.notna().any() else None),
        )
        .reset_index()
    )
    orders["year_month"] = orders["purchase"].dt.strftime("%Y-%m")
    orders["purchase_date"] = orders["purchase"].dt.date
    return orders


def main() -> None:
    out = HERE / "pbix_data"
    out.mkdir(exist_ok=True)
    items = build_items(HERE.parent / "data")
    orders = build_orders(items)
    orders[ORDER_COLUMNS].to_csv(out / "orders_flat.csv", index=False)
    items[ITEM_COLUMNS].to_csv(out / "items_flat.csv", index=False)
    print(f"orders_flat: {len(orders):,} rows | items_flat: {len(items):,} rows")


if __name__ == "__main__":
    main()
