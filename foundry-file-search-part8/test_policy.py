import unittest
from types import SimpleNamespace
from policy_search import documents, validate


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.source = documents()["refunds.txt"]
        self.hit = SimpleNamespace(filename="refunds.txt", text=self.source)
        self.answer = dict(rule="R1", quote=self.source.splitlines()[1])

    def test_exact_quote(self):
        self.assertEqual(validate(self.answer, [self.hit])[0], "R1")

    def test_changed_threshold(self):
        self.answer["quote"] = self.answer["quote"].replace("5", "3")
        with self.assertRaises(ValueError):
            validate(self.answer, [self.hit])

    def test_wrong_file(self):
        self.hit.filename = "delivery.txt"
        with self.assertRaises(ValueError):
            validate(self.answer, [self.hit])

    def test_missing_search_evidence(self):
        with self.assertRaises(ValueError):
            validate(self.answer, [])

    def test_unsupported_question(self):
        self.assertEqual(validate({"rule": "UNKNOWN"}, [self.hit])[2], "-")
