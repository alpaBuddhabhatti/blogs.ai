"""Part 12. Fictional refund requests. No sending, payment or external writes to orders."""
import argparse
import asyncio
import json
import sqlite3
import subprocess
import sys
from contextlib import closing, nullcontext
from datetime import datetime, timezone
from pathlib import Path
from agent_framework import MCPStdioTool
from policy_search import documents, search_session

ROOT = Path(__file__).resolve().parent
DB = ROOT / "reviews.sqlite"
QUESTION = "My parcel hasn't arrived. Can I get a refund?"
REPLIES = {
    "R2": "Please check tracking again on day five after the promised date.",
    "D1": "Tracking shows delivered. Please ask support to investigate.",
    "R3": "A refund is already recorded. Please check its status with support.",
    "D2": "Please verify your order number so we can look it up.",
    "WAIT": "Your request is awaiting review.",
    "PAYMENT_REVIEW": "Your refund was approved. Payment has not been issued.",
    "DECLINED": "Your request was declined. Please contact support for details.",
}


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS reviews(
        id TEXT PRIMARY KEY, evidence TEXT, status TEXT DEFAULT 'PENDING',
        reviewer TEXT, reason TEXT, decided_at TEXT)""")
    return db


def get(db, key):
    return db.execute("SELECT * FROM reviews WHERE id=?", (key,)).fetchone()


def expected(order):
    if order is None:
        return "D2"
    if order["status"] == "in transit" and isinstance(order.get("days"), int):
        return "R1" if order["days"] >= 5 else "R2"
    return {"delivered": "D1", "refunded": "R3"}.get(order["status"], "UNKNOWN")


def powerfx(status, reviewer):
    dll = ROOT / "bin/Release/net10.0/Refunds.dll"
    if not dll.exists():
        raise RuntimeError("Run dotnet build -c Release first.")
    out = subprocess.run(["dotnet", str(dll), status or "", str(bool((reviewer or "").strip()))],
                         capture_output=True, text=True, check=True, timeout=30)
    return out.stdout.strip()


def preview(route):
    if route not in REPLIES:
        print("STOP | Check the record. No customer reply.")
    else:
        print("Customer preview:", REPLIES[route])
    return route


def show(row):
    if row is None:
        return preview("CHECK_RECORD")
    route = powerfx(row["status"], row["reviewer"])
    print(f"Order {row['id']} | {row['status']} | Power Fx: {route}")
    return preview(route)


def decide(db, key, choice, reviewer, reason):
    state = {"approve": "APPROVED", "reject": "REJECTED"}.get(choice.strip().lower())
    if not state or not reviewer.strip() or not reason.strip():
        raise ValueError("Decision, reviewer and reason required. No change made.")
    with db:
        changed = db.execute("""UPDATE reviews SET status=?, reviewer=?, reason=?, decided_at=?
            WHERE id=? AND status='PENDING'""",
            (state, reviewer.strip(), reason.strip(), datetime.now(timezone.utc).isoformat(), key))
        if changed.rowcount != 1:
            raise ValueError("No pending request. No change made.")
    return show(get(db, key))


def process(db, key, order, agents=None):
    rule = expected(order)
    if rule == "UNKNOWN" or (order and order["id"] != key):
        return preview("CHECK_RECORD")
    source = "refunds.txt" if rule.startswith("R") else "delivery.txt"
    clause = next(line for line in documents()[source].splitlines() if line.startswith(rule + ". "))
    if agents:
        ask, agent = agents
        facts = json.dumps(order) if order else "Order not found. No tracking record."
        if order and order["status"] != "in transit":
            facts = order["status"] + ". No event date supplied."
        summary = agent("Order Agent", "Summarise tracking only. Days means time since promised date, never a delivery timestamp.", facts)
        print("Order Agent:", summary)
        # Python handles dates. The agent finds the policy for this category.
        queries = {
            "R1": "Parcel still in transit at least five calendar days past the promised date.",
            "R2": "Parcel still in transit fewer than five calendar days past the promised date.",
            "D1": "Tracking says delivered but the parcel is reported missing.",
            "D2": "The order cannot be found.",
            "R3": "An existing refund is already recorded.",
        }
        try:
            found = ask(queries[rule] + " Which policy applies to this situation?")
        except (ValueError, KeyError, RuntimeError):
            print("Unverified policy evidence.")
            return preview("CHECK_RECORD")
        if found != (rule, clause, source):
            print(f"Policy mismatch: expected {rule}, received {found[0]}.")
            return preview("CHECK_RECORD")
        print("Policy Agent:", source, rule)
        draft = agent("Response Agent", "Recommend only the quoted step. Never infer delivery date or claim an action was taken.",
                      QUESTION + "\n" + facts + "\n" + summary + "\n" + clause)
        print("Internal draft:", draft)
    else:
        print("Local policy:", source, rule)
    if rule != "R1":
        return preview(rule)
    with db:
        db.execute("INSERT OR IGNORE INTO reviews(id,evidence) VALUES (?,?)", (key, clause))
    return show(get(db, key))


async def submit(db, ids, live=False):
    results = {}
    async with MCPStdioTool(name="Orders", command=sys.executable, load_prompts=False,
                            args=[str(ROOT / "server.py")]) as server:
        with (search_session() if live else nullcontext()) as agents:
            for key in ids:
                print(f"\nOrder {key}")
                existing = get(db, key)
                if existing:
                    results[key] = show(existing)
                    continue
                data = await server.call_tool("lookup_order", order_id=key)
                rows = json.loads(data[0].text)["result"]
                if len(rows) > 1:
                    raise ValueError("Ambiguous order")
                order = rows[0] if rows else None
                print("MCP:", order if order else "Order not found")
                results[key] = process(db, key, order, agents)
    return results


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["submit", "review", "status"])
    parser.add_argument("ids", nargs="+", choices=list("ABCDEF"))
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live and args.action != "submit":
        parser.error("Only submit supports --live")
    with closing(connect(DB)) as db:
        if args.action == "submit":
            print(QUESTION)
            asyncio.run(submit(db, args.ids, args.live))
            return
        for key in args.ids:
            row = get(db, key)
            if not row:
                print("Order", key, "| No review on file.")
                continue
            route = show(row)
            if args.action == "review" and route == "WAIT":
                print(row["evidence"])
                choice = input("Decision (approve/reject): ")
                reviewer = input("Reviewer alias: ")
                reason = input("Internal reason: ")
                decide(db, key, choice, reviewer, reason)


if __name__ == "__main__":
    cli()
