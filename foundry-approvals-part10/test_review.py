import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from main import connect, submit, get, decide, PREVIEWS


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.sqlite"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)
        submit(self.db, "B")

    def test_pending_survives_restart(self):
        other = connect(self.path)
        self.addCleanup(other.close)
        self.assertEqual(get(other, "B")["status"], "PENDING")

    def test_approve(self):
        decide(self.db, "B", "approve", "Alex", "Reviewed")
        row = get(self.db, "B")
        self.assertEqual(row["status"], "APPROVED")
        self.assertEqual(row["reviewer"], "Alex")
        self.assertTrue(row["decided_at"])
        self.assertIn("not been issued", PREVIEWS[row["status"]])

    def test_reject(self):
        decide(self.db, "B", "reject", "Sam", "New tracking evidence")
        row = get(self.db, "B")
        self.assertEqual(row["status"], "REJECTED")
        self.assertEqual(row["reason"], "New tracking evidence")
        self.assertNotIn(row["reason"], PREVIEWS[row["status"]])

    def test_cannot_reverse_or_reopen(self):
        decide(self.db, "B", "approve", "Alex", "Reviewed")
        submit(self.db, "B")
        with self.assertRaises(ValueError):
            decide(self.db, "B", "reject", "Sam", "Retry")
        self.assertEqual(get(self.db, "B")["status"], "APPROVED")

    def test_invalid_input(self):
        for fields in [("yes","Alex","ok"),("approve"," ","ok"),("reject","Sam"," ")]:
            with self.assertRaises(ValueError):
                decide(self.db, "B", *fields)
        self.assertEqual(get(self.db, "B")["status"], "PENDING")

    def test_day_four(self):
        submit(self.db, "A")
        self.assertIsNone(get(self.db, "A"))
        with self.assertRaises(ValueError):
            decide(self.db, "A", "approve", "Alex", "Too early")

    def test_policy_mismatch(self):
        search = MagicMock()
        search.__enter__.return_value.return_value = ("R1", "wrong", "refunds.txt")
        with patch("main.search_session", return_value=search), self.assertRaises(ValueError):
            submit(self.db, "A", True)
        self.assertIsNone(get(self.db, "A"))
