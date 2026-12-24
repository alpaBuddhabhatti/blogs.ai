import asyncio
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from main import connect, get, submit, process, decide, powerfx, show, expected


class RefundTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "reviews.sqlite"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)
        self.record = {"id": "B", "status": "in transit", "days": 5}

    def pending(self):
        self.assertEqual(process(self.db, "B", self.record), "WAIT")

    def test_01_mcp_six_orders(self):
        results = asyncio.run(submit(self.db, list("ABCDEF")))
        self.assertEqual(results, dict(A="R2", B="WAIT", C="WAIT", D="D1", E="R3", F="D2"))
        self.assertEqual(self.db.execute("SELECT id FROM reviews ORDER BY id").fetchall()[0][0], "B")
        self.assertEqual(self.db.execute("SELECT count(*) FROM reviews").fetchone()[0], 2)

    def test_02_threshold(self):
        self.assertEqual([expected(dict(self.record, days=n)) for n in (4,5,6)], ["R2","R1","R1"])

    def test_03_pending_after_restart(self):
        self.pending()
        other = connect(self.path)
        self.addCleanup(other.close)
        self.assertEqual(show(get(other, "B")), "WAIT")

    def test_04_approve_unpaid(self):
        self.pending()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(decide(self.db, "B", "approve", "Alex", "Lost"), "PAYMENT_REVIEW")
        self.assertIn("Payment has not been issued", out.getvalue())

    def test_05_reject_private_note(self):
        self.pending()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(decide(self.db, "B", "reject", "Sam", "Private note"), "DECLINED")
        self.assertNotIn("Private note", out.getvalue())
        self.assertEqual(get(self.db, "B")["reason"], "Private note")

    def test_06_block_duplicate(self):
        self.pending()
        decide(self.db, "B", "approve", "Alex", "Lost")
        with self.assertRaises(ValueError):
            decide(self.db, "B", "reject", "Sam", "Retry")
        self.assertEqual(asyncio.run(submit(self.db, ["B"]))["B"], "PAYMENT_REVIEW")

    def test_07_missing_reviewer(self):
        self.assertEqual(powerfx("APPROVED", " "), "CHECK_RECORD")

    def test_08_unknown_status(self):
        self.assertEqual(powerfx("CANCELLED", "Alex"), "CHECK_RECORD")

    def test_09_invalid_inputs(self):
        self.pending()
        for args in [("yes","Alex","OK"),("approve","","OK"),("reject","Sam"," ")]:
            with self.assertRaises(ValueError):
                decide(self.db, "B", *args)
        self.assertEqual(get(self.db, "B")["status"], "PENDING")

    def test_10_wrong_policy(self):
        agents = (lambda q: ("R2","wrong","refunds.txt"), lambda *args: "summary")
        self.assertEqual(process(self.db, "B", self.record, agents), "CHECK_RECORD")
        self.assertIsNone(get(self.db, "B"))

    def test_11_no_order_no_approval(self):
        with self.assertRaises(ValueError):
            decide(self.db, "F", "approve", "Alex", "Test")

    def test_12_wrong_order(self):
        self.assertEqual(process(self.db, "C", self.record), "CHECK_RECORD")
        self.assertIsNone(get(self.db, "C"))


    def test_13_bad_evidence_stops_order(self):
        def missing(question):
            raise ValueError("Unverified")
        self.assertEqual(process(self.db, "B", self.record, (missing, lambda *args: "draft")), "CHECK_RECORD")
        self.assertIsNone(get(self.db, "B"))

    def test_14_fabricated_source(self):
        from types import SimpleNamespace
        from policy_search import validate
        with self.assertRaises(ValueError):
            validate({"rule": "R1"}, [SimpleNamespace(filename="refunds.txt", text="R1. Always pay.")])

    def test_15_preview_ignores_generated_promise(self):
        from policy_search import documents
        line = documents()["refunds.txt"].splitlines()[1]
        agents = (lambda q: ("R1", line, "refunds.txt"), lambda *args: "Already paid.")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(process(self.db, "B", self.record, agents), "WAIT")
        self.assertEqual(out.getvalue().splitlines()[-1], "Customer preview: Your request is awaiting review.")
