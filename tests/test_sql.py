"""Run every SQL file on a small made-up dataset with known answers."""

import sqlite3
from pathlib import Path

import pytest

SQL = sorted((Path(__file__).parent.parent / "sql").glob("0*.sql"))


@pytest.fixture
def con():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE olist_orders (order_id, customer_id, order_status,
            order_purchase_timestamp, order_delivered_customer_date, order_estimated_delivery_date);
        CREATE TABLE olist_order_items (order_id, order_item_id, product_id, seller_id, price, freight_value);
        CREATE TABLE olist_customers (customer_id, customer_state);
        CREATE TABLE olist_sellers (seller_id, seller_state);
        CREATE TABLE olist_products (product_id, product_category_name, product_weight_g);
        CREATE TABLE product_category_name_translation (product_category_name, product_category_name_english);

        INSERT INTO olist_customers VALUES ('c1','SP'), ('c2','RJ'), ('c3','RJ');
        INSERT INTO olist_sellers VALUES ('s1','SP'), ('s2','RJ');
        INSERT INTO olist_products VALUES ('p1','eletronicos',500);
        INSERT INTO product_category_name_translation VALUES ('eletronicos','electronics');
        INSERT INTO olist_orders VALUES
            ('o1','c1','delivered','2018-01-01','2018-01-05','2018-01-10'),
            ('o2','c2','delivered','2018-01-01','2018-01-21','2018-01-10'),
            ('o3','c3','canceled', '2018-01-01',NULL,        '2018-01-10');
        -- o1 stays in SP; o2 is split between a seller in SP and one in RJ; o3 was cancelled
        INSERT INTO olist_order_items VALUES
            ('o1',1,'p1','s1',100,10),
            ('o2',1,'p1','s1',100,30),
            ('o2',2,'p1','s2',100,10),
            ('o3',1,'p1','s1',100,99);
    """)
    return con


def run(con, prefix):
    """Return the rows of each statement in one SQL file, without sqlite3 dot commands."""
    path = next(p for p in SQL if p.name.startswith(prefix))
    text = "\n".join(row for row in path.read_text(encoding="utf-8").splitlines() if not row.startswith("."))
    results, statement = [], ""
    for line in text.splitlines():
        statement += line + "\n"
        if sqlite3.complete_statement(statement):
            results.append(con.execute(statement).fetchall())
            statement = ""
    return results


@pytest.mark.parametrize("path", SQL, ids=lambda p: p.name)
def test_every_file_runs(con, path):
    assert run(con, path.name)


def test_baseline_ignores_cancelled_orders(con):
    orders, gmv, freight, pct, per_order, _ = run(con, "02")[0][0]
    assert (orders, gmv, freight) == (2, 300, 50)
    assert pct == pytest.approx(16.67)
    assert per_order == 25


def test_interstate_share(con):
    flows = {row[0]: row[1:] for row in run(con, "03")[1]}
    assert flows["interstate"] == (1, 30.0, 60.0)
    assert flows["intrastate"] == (2, 10.0, 40.0)


def test_split_orders(con):
    _, pct_of_orders, split, single = run(con, "06")[2][0]
    assert (pct_of_orders, split, single) == (50.0, 40.0, 10.0)
