"""Read-only preview of the retail lab. No Azure connection required."""
from retail import DB, query


def table(title, rows):
    print("\n" + title)
    if not rows:
        print("No rows")
        return
    cells = [list(rows[0])] + [list(map(str, row.values())) for row in rows]
    widths = [max(map(len, col)) for col in zip(*cells)]
    for i, row in enumerate(cells):
        print(" | ".join(value.ljust(width) for value, width in zip(row, widths)))
        if i == 0:
            print("-+-".join("-" * width for width in widths))


def show_data():
    if not DB.exists():
        raise SystemExit("Run python retail.py first.")
    print("retail.sqlite  /  Synthetic electronics data  /  August and September 2026")
    for name, sample in [
        ("products", "SELECT * FROM products ORDER BY sku"),
        ("orders", """SELECT * FROM orders WHERE store=1
                       AND day IN ('2026-08-01','2026-09-01')
                       ORDER BY day, sku, id"""),
        ("inventory", """SELECT * FROM inventory WHERE store=1
                          AND day IN ('2026-09-12','2026-09-13') ORDER BY day, sku"""),
    ]:
        count = query(f"SELECT count(*) AS n FROM {name}")[0]["n"]
        label = "all rows" if name == "products" else "sample from store 1"
        table(f"{name}  /  {count:,} rows  /  {label}", query(sample))

    rows = query("""
        SELECT sku,
               sum(CASE WHEN day LIKE '2026-08-%' THEN price_gbp*units ELSE 0 END) AS August,
               sum(CASE WHEN day LIKE '2026-09-%' THEN price_gbp*units ELSE 0 END) AS September
        FROM orders JOIN products USING(sku) GROUP BY sku ORDER BY sku
    """)
    rows.append(dict(sku="Total", August=sum(r["August"] for r in rows),
                     September=sum(r["September"] for r in rows)))
    for row in rows:
        a, b = row["August"], row["September"]
        row.update(August=f"{a:,}", September=f"{b:,}", Change=f"{b-a:+,}",
                   Percent=f"{(b-a)/a:+.1%}" if a else "n/a")
    table("Revenue across all stores (GBP)", rows)


if __name__ == "__main__":
    show_data()
