"""Local human review demo. No payment, messaging or order-system access."""
import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from policy_search import documents, search_session

ROOT = Path(__file__).resolve().parent
PREVIEWS = {
    "PENDING": "Your request is awaiting review.",
    "APPROVED": "Your refund was approved. Payment has not been issued.",
    "REJECTED": "Your refund request was declined. Contact support for details.",
}


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS reviews (
        order_id TEXT PRIMARY KEY, days INTEGER NOT NULL, evidence TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK(status IN ('PENDING','APPROVED','REJECTED')),
        reviewer TEXT, reason TEXT, decided_at TEXT)""")
    return db


def get(db, order):
    return db.execute("SELECT * FROM reviews WHERE order_id=?", (order,)).fetchone()


def submit(db, order, live=False):
    if get(db, order):
        return
    days = {"A": 4, "B": 5}[order]
    expected = "R1" if days >= 5 else "R2"
    policy = documents()["refunds.txt"].splitlines()
    quote = next(line for line in policy if line.startswith(expected + ". "))
    origin = "Local policy"
    if live:
        question = f"My parcel is still in transit {days} days past the promised date. Can I request a refund review?"
        with search_session() as ask:
            rule, evidence, source = ask(question)
        if (rule, evidence, source) != (expected, quote, "refunds.txt"):
            raise ValueError("Policy mismatch. Stop for manual investigation.")
        origin = "Foundry File Search"
    print(f"{origin} | refunds.txt | {expected}")
    if expected == "R2":
        print("WAIT | Check tracking on day 5. No review created.")
        return
    with db:
        db.execute("INSERT OR IGNORE INTO reviews(order_id,days,evidence) VALUES (?,?,?)",
                   (order, days, quote))


def decide(db, order, choice, reviewer, reason):
    status = {"approve": "APPROVED", "reject": "REJECTED"}.get(choice.strip().lower())
    if not status or not reviewer.strip() or not reason.strip():
        raise ValueError("Enter approve or reject, reviewer and reason. No change made.")
    with db:
        changed = db.execute("""UPDATE reviews SET status=?, reviewer=?, reason=?, decided_at=?
            WHERE order_id=? AND status='PENDING'""",
            (status, reviewer.strip(), reason.strip(), datetime.now(timezone.utc).isoformat(timespec="seconds"), order))
        if changed.rowcount != 1:
            raise ValueError("No pending request. No change made.")


def show(row):
    if row is None:
        print("No review on file.")
        return
    print(f"Order {row['order_id']} | In transit | {row['days']} days late | {row['status']}")
    if row["reviewer"]:
        print(f"Reviewer: {row['reviewer']} | {row['decided_at']}")
        print("Internal note:", row["reason"])
    print("Customer preview:", PREVIEWS[row["status"]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["submit", "review", "status"])
    parser.add_argument("order", choices=["A", "B"])
    parser.add_argument("--lab", choices=["one", "two"], default="one")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live and args.action != "submit":
        parser.error("--live is only for submit")
    print(f"Lab {args.lab} | Simulation only | No payments or emails")
    with closing(connect(ROOT / f"lab-{args.lab}.sqlite")) as db:
        order = args.order
        if args.action == "submit":
            submit(db, order, args.live)
        row = get(db, order)
        show(row)
        if args.action == "review" and row and row["status"] == "PENDING":
            print(row["evidence"])
            print("R4. Human approval is required before payment.")
            choice = input("Decision (approve/reject): ")
            reviewer = input("Reviewer (demo alias): ")
            reason = input("Internal reason: ")
            decide(db, order, choice, reviewer, reason)
            show(get(db, order))


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("Review interrupted. Check status before retrying.")
    except ValueError as error:
        raise SystemExit(str(error))
