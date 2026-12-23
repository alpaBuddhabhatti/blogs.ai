"""Reproducible electronics orders and daily inventory snapshots."""
import sqlite3
from pathlib import Path
from contextlib import closing

DB = Path(__file__).with_name("retail.sqlite")


def seed(path=DB, september_headphones=44):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
        BEGIN;
        CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY, price_gbp INTEGER);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, day TEXT, store INTEGER,
                                          sku TEXT, units INTEGER);
        CREATE TABLE IF NOT EXISTS inventory(day TEXT, store INTEGER, sku TEXT, on_hand INTEGER,
                                             PRIMARY KEY(day, store, sku));
        DELETE FROM orders;
        DELETE FROM inventory;
        DELETE FROM products;
        """)
        db.executemany("INSERT INTO products VALUES (?,?)", [("Tablet", 200), ("Headphones", 100)])
        for month, days in [(8, 31), (9, 30)]:
            for store in range(1, 11):
                for sku in ("Tablet", "Headphones"):
                    shortage = month == 9 and store <= 4 and sku == "Tablet"
                    units = 25 if sku == "Tablet" else 50
                    if month == 9:
                        units = (10 if shortage else 25) if sku == "Tablet" else september_headphones
                    for day in range(1, days + 1):
                        date = f"2026-{month:02}-{day:02}"
                        empty = shortage and day > 12
                        db.execute("INSERT INTO inventory VALUES (?,?,?,?)",
                                   (date, store, sku, 0 if empty else 20))
                        # One unit per order, spread over the available days.
                        available = 12 if shortage else days
                        count = 0 if empty else units // available + int(day <= units % available)
                        for _ in range(count):
                            db.execute("INSERT INTO orders(day,store,sku,units) VALUES (?,?,?,1)",
                                       (date, store, sku))


def query(sql, path=DB):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql)]


if __name__ == "__main__":
    seed()
    seed(DB.with_name("variant.sqlite"), september_headphones=50)
    print("Created retail.sqlite and variant.sqlite")



