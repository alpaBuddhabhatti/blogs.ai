"""Read-only MCP server for fictional orders."""
import json
from pathlib import Path
from mcp.server.mcpserver import MCPServer

server = MCPServer("Orders")


@server.tool()
def lookup_order(order_id: str) -> list[dict]:
    """Get a sample order by ID. An empty list means no order was found."""
    orders = json.loads(Path(__file__).with_name("orders.json").read_text())
    return [order for order in orders if order["id"] == order_id]


if __name__ == "__main__":
    server.run(transport="stdio")
