"""Load the Olist CSV files (data/*.csv) into SQLite (olist.db). An existing olist.db is replaced."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

DATA, DB = Path("data"), Path("olist.db")


def load(data: Path, db: Path) -> dict[str, int]:
    """One table per CSV file, named after the file. Returns the number of rows of each table."""
    files = sorted(data.glob("*.csv"))
    if not files:
        sys.exit(f"No CSV files in {data}/. Download the Olist dataset from Kaggle and unzip it there.")
    db.unlink(missing_ok=True)
    counts = {}
    with closing(sqlite3.connect(db)) as con, con:
        for path in files:
            table = path.stem.removesuffix("_dataset")
            frame = pd.read_csv(path)
            frame.to_sql(table, con, index=False)
            counts[table] = len(frame)
        con.execute("CREATE INDEX idx_items_order ON olist_order_items(order_id)")
        con.execute("CREATE INDEX idx_orders_customer ON olist_orders(customer_id)")
    return counts


if __name__ == "__main__":
    for table, rows in load(DATA, DB).items():
        print(f"loaded {table}: {rows:,} rows")
    print(f"done -> {DB}")
