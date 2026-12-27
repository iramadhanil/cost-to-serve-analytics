"""The two Python scripts, on CSV files shaped like the Olist dataset."""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "dashboard")]

import build_flat_data  # noqa: E402

import load_data  # noqa: E402

FILES = {
    "olist_orders_dataset.csv": """order_id,customer_id,order_status,order_purchase_timestamp,order_delivered_customer_date,order_estimated_delivery_date
o1,c1,delivered,2018-01-01 10:00:00,2018-01-05 09:00:00,2018-01-10
o2,c2,delivered,2018-01-01 10:00:00,2018-01-21 12:00:00,2018-01-10
o3,c1,delivered,2018-01-01 10:00:00,2018-04-01 12:00:00,2018-01-10
o4,c1,canceled,2018-01-01 10:00:00,,2018-01-10
o5,c1,delivered,2018-01-01 10:00:00,,2018-01-10
""",
    "olist_order_items_dataset.csv": """order_id,order_item_id,product_id,seller_id,price,freight_value
o1,1,p1,s1,100,10
o2,1,p1,s1,100,30
o2,2,p2,s2,50,10
o3,1,p1,s1,100,99
o4,1,p1,s1,100,99
o5,1,p1,s1,100,99
""",
    "olist_customers_dataset.csv": "customer_id,customer_state\nc1,SP\nc2,RJ\n",
    "olist_sellers_dataset.csv": "seller_id,seller_state\ns1,SP\ns2,SP\n",
    "olist_products_dataset.csv": "product_id,product_category_name,product_weight_g\np1,eletronicos,500\np2,,100\n",
    "product_category_name_translation.csv": "product_category_name,product_category_name_english\neletronicos,electronics\n",
}


@pytest.fixture
def data(tmp_path):
    for name, text in FILES.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def test_load_creates_the_tables_the_sql_uses(data, tmp_path):
    db = tmp_path / "olist.db"
    db.write_text("an old file is replaced")
    counts = load_data.load(data, db)
    assert counts["olist_orders"] == 5 and counts["product_category_name_translation"] == 1
    con = sqlite3.connect(db)
    assert con.execute("SELECT SUM(freight_value) FROM olist_order_items").fetchone() == (347,)


def test_load_without_data_explains_what_to_do(tmp_path):
    with pytest.raises(SystemExit, match="Kaggle"):
        load_data.load(tmp_path, tmp_path / "olist.db")


def test_flat_tables(data):
    items = build_flat_data.build_items(data)
    orders = build_flat_data.build_orders(items).set_index("order_id")
    # o3 took 90 days, o4 was cancelled, o5 has no delivery date
    assert list(orders.index) == ["o1", "o2"]
    assert orders.loc["o1", ["gmv", "freight", "delivery_days", "is_on_time"]].tolist() == [100, 10, 3, 1]
    assert orders.loc["o2", ["gmv", "freight", "delivery_days", "is_on_time"]].tolist() == [150, 40, 20, 0]
    assert items["category"].tolist() == ["electronics", "electronics", "unknown"]
    assert items["is_interstate"].tolist() == [0, 1, 1]
