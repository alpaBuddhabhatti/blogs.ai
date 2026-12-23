"""Part 7. Run the two MCP reports locally or investigate with three agents."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from agent_framework import MCPStdioTool
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import SequentialBuilder
from azure.identity import AzureCliCredential
from dotenv import load_dotenv
from retail import DB, seed

ROOT = Path(__file__).resolve().parent
QUESTION = "Why did electronics revenue fall in September 2026 compared with August, and what should we check before ordering more stock?"


def split_tools(server):
    available = {f.name: f for f in server.functions}
    return [available["compare_sales"]], [available["stockout_history"]], []


def build(client, server):
    sales_tools, stock_tools, advisor_tools = split_tools(server)
    shared = ("Use only this run's evidence. If a report is missing, flag it and avoid "
              "unsupported conclusions. Stockouts and revenue changes coincide but cannot prove causation. Never claim a stockout caused a loss. Limit your response to 80 words. ")
    sales = client.as_agent(
        name="SalesAnalyst", tools=sales_tools,
        instructions=shared + "Call compare_sales. Report total GBP revenue in each month, "
        "the percentage change and separate GBP changes for tablets stores 1-4, tablets stores 5-10 and headphones all stores. ALL is already "
        "the total. State which stores and products to check. Do not guess causes.")
    inventory = client.as_agent(
        name="InventoryAnalyst", tools=stock_tools,
        instructions=shared + "Call stockout_history. Match the sales report by product "
        "and store. Compare August and September zero-stock days and flag any revenue "
        "drop without recorded stockouts. Do not infer lost demand.")
    advisor = client.as_agent(
        name="BusinessAdvisor", tools=advisor_tools,
        instructions=shared + "Use both analysts' reports. Reconcile the total GBP and "
        "percentage decline by product. List tablet stores 1-4, tablet stores 5-10, and headphones separately. Give GBP changes. Never combine categories. Separate evidence from possible causes. Recommend "
        "a specific follow-up only for products with declining revenue. Do not equate "
        "a revenue difference with lost sales or order quantities.")
    return SequentialBuilder(
        participants=[sales, inventory, advisor],
        intermediate_output_from=[sales, inventory],
    ).build()


async def reports(server):
    async def read(name):
        result = await server.call_tool(name)
        return json.loads(result[0].text)["result"]
    return await read("compare_sales"), await read("stockout_history")


async def run(variant=False, offline=False):
    database = DB.with_name("variant.sqlite") if variant else DB
    if not database.exists():
        raise SystemExit("Run python retail.py first.")
    print("Dataset:", database.name)
    async with MCPStdioTool(name="Retail", command=sys.executable, load_prompts=False,
                            args=[str(ROOT / "server.py"), database.name]) as server:
        if offline:
            sales, stock = await reports(server)
            print("compare_sales | GBP")
            for sku in ("Tablet", "Headphones", "ALL"):
                rows = [r for r in sales if r["sku"] == sku]
                a, b = (sum(r[m] for r in rows) for m in ("august", "september"))
                print(f"{sku:12} {a:>7,} -> {b:>7,}   {b-a:+,} ({(b-a)/a:+.0%})")
            print("stockout_history | September zero-stock days")
            for r in stock:
                if r["september_zero_days"]:
                    print(r["sku"], "store", r["store"], ":", r["september_zero_days"])
            return
        load_dotenv(ROOT / ".env")
        if not all(os.getenv(k) for k in ("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")):
            raise SystemExit("Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL in .env.")
        client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                                   model=os.environ["FOUNDRY_MODEL"], credential=AzureCliCredential())
        workflow = build(client, server)
        print(QUESTION)
        received = set()
        result = await workflow.run(QUESTION)
        for event in result:
            if event.type not in ("intermediate", "output"):
                continue
            report = event.data
            if report.messages[-1].author_name in received or not report.text:
                continue
            print(f"\n[{report.messages[-1].author_name}]\n{report.text}")
            received.add(report.messages[-1].author_name)
        if received != {"SalesAnalyst", "InventoryAnalyst", "BusinessAdvisor"}:
            raise RuntimeError(f"Incomplete workflow. Received reports from {received}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Check MCP reports without Azure")
    parser.add_argument("--variant", action="store_true", help="Use unchanged headphone sales")
    args = parser.parse_args()
    asyncio.run(run(args.variant, args.offline))



