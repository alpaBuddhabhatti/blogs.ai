"""Exercise the CLI and the Part 10 bridge using temporary SQLite examples."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing

ROOT = Path(__file__).resolve().parent
examples = [
    ("PENDING", None, "WAIT", "Await a decision."),
    ("APPROVED", "Alex", "PAYMENT_REVIEW", "No payment issued."),
    ("REJECTED", "Sam", "DECLINED", "No email sent."),
    ("APPROVED", " ", "CHECK_RECORD", "No customer message."),
    ("UNKNOWN", "Alex", "CHECK_RECORD", "No customer message.")
]


def invoke(path):
    return subprocess.run([sys.executable, "from_part10.py", str(path)],
                          cwd=ROOT, capture_output=True, text=True)


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "temporary review.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE reviews(order_id TEXT, status TEXT, reviewer TEXT)")
        missing = invoke(path)
        if not missing.returncode or "No review" not in missing.stderr:
            raise AssertionError("Missing order should stop")
        for status, reviewer, expected, message in examples:
            db.execute("DELETE FROM reviews")
            db.execute("INSERT INTO reviews VALUES ('B',?,?)", (status, reviewer))
            db.commit()
            result = invoke(path)
            if result.returncode or f"Power Fx route: {expected}\n" not in result.stdout or message not in result.stdout:
                raise AssertionError(result.stderr + result.stdout)
            print(result.stdout)
    print("PASS | All four routes, unexpected status and missing order")
