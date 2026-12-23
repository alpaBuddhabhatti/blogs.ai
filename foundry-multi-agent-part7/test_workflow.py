"""Exercise both databases through MCP without an Azure login."""
import unittest
import sys
from main import MCPStdioTool, ROOT, split_tools, reports


class RetailTests(unittest.IsolatedAsyncioTestCase):
    async def check_case(self, filename, expected):
        async with MCPStdioTool(name="Retail", command=sys.executable, load_prompts=False,
                               args=[str(ROOT / "server.py"), filename]) as server:
            tools = split_tools(server)
            self.assertEqual([[f.name for f in group] for group in tools],
                             [["compare_sales"], ["stockout_history"], []])
            sales, inventory = await reports(server)
            total = sales.pop()
            self.assertEqual((total["august"], total["september"]), (100000, expected))
            self.assertEqual(sum(r["september"] for r in sales), expected)
            self.assertEqual(sum(r["change_gbp"] for r in sales if r["sku"] == "Tablet"), -12000)
            self.assertEqual([(r["sku"], r["store"], r["september_zero_days"])
                              for r in inventory if r["september_zero_days"]],
                             [("Tablet", i, 18) for i in range(1, 5)])

    async def test_original(self):
        await self.check_case("retail.sqlite", 82000)

    async def test_variant(self):
        await self.check_case("variant.sqlite", 88000)
