import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from retail import seed, query
from server import compare_sales, stockout_history


class RetailTest(unittest.TestCase):
    def test_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "test.sqlite"
            seed(db)
            seed(db)
            with patch("server.query", lambda sql: query(sql, db)):
                sales = compare_sales()
                stock = stockout_history()
            self.assertEqual(len(sales), 21)
            self.assertEqual(len(stock), 20)
            total = sales.pop()
            self.assertEqual((total["august"], total["september"], total["change_pct"]),
                             (100000, 82000, -18))
            zero = {(r["sku"], r["store"]) for r in stock if r["september_zero_days"]}
            self.assertEqual(zero, {("Tablet", n) for n in range(1, 5)})
            self.assertEqual(sum(r["september_zero_days"] for r in stock), 72)
            self.assertEqual(sum(r["august_zero_days"] for r in stock), 0)
            self.assertEqual(sum(r["change_gbp"] for r in sales
                                 if (r["sku"], r["store"]) in zero), -12000)
            self.assertEqual(sum(r["change_gbp"] for r in sales
                                 if r["sku"] == "Headphones"), -6000)


    def test_workshop_variant(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "variant.sqlite"
            seed(db, september_headphones=50)
            with patch("server.query", lambda sql: query(sql, db)):
                self.assertEqual(compare_sales()[-1]["change_pct"], -12)
                self.assertEqual(sum(r["september_zero_days"] for r in stockout_history()), 72)
