"""Optional local bridge from Part 10. No database writes or customer messages."""
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_order(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            "SELECT status, reviewer FROM reviews WHERE order_id = ?", ("B",)
        ).fetchone()
    if row is None:
        raise SystemExit("No review for Order B. Submit it in Part 10 first.")
    return row[0] or "", "present" if (row[1] or "").strip() else ""


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python from_part10.py PATH_TO_LAB.sqlite")
    status, reviewer = read_order(Path(sys.argv[1]))
    subprocess.run(["dotnet", "run", "--no-build", "--", "--record", status, reviewer],
                   cwd=ROOT, check=True)
