"""Expose only two fixed read-only reports. Keep stdout for MCP."""
from mcp.server.mcpserver import MCPServer
import sys
from retail import DB, query as read_rows

def query(sql):
    return read_rows(sql, DB.with_name("variant.sqlite") if sys.argv[1:] == ["variant.sqlite"] else DB)


server = MCPServer("Retail")


@server.tool()
def compare_sales() -> list[dict]:
    """August vs September 2026 electronics revenue in GBP by product and store, plus total."""
    rows = query("""
        SELECT sku, store,
          sum(CASE WHEN substr(day,6,2)='08' THEN units*price_gbp ELSE 0 END) AS august,
          sum(CASE WHEN substr(day,6,2)='09' THEN units*price_gbp ELSE 0 END) AS september
        FROM orders JOIN products USING(sku) GROUP BY sku, store ORDER BY sku, store
    """)
    rows.append(dict(sku="ALL", store="ALL",
                     august=sum(r["august"] for r in rows),
                     september=sum(r["september"] for r in rows)))
    for row in rows:
        row["change_gbp"] = row["september"] - row["august"]
        row["change_pct"] = round(100 * row["change_gbp"] / row["august"], 2) if row["august"] else None
    return rows


@server.tool()
def stockout_history() -> list[dict]:
    """Count daily zero-stock observations by product and store in August and September 2026."""
    return query("""
        SELECT sku, store,
          sum(substr(day,6,2)='08' AND on_hand=0) AS august_zero_days,
          sum(substr(day,6,2)='09' AND on_hand=0) AS september_zero_days
        FROM inventory GROUP BY sku, store ORDER BY sku, store
    """)


if __name__ == "__main__":
    server.run(transport="stdio")


