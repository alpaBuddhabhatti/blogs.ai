import unittest
from main import CASES, route, customer_reply


class RefundTests(unittest.TestCase):
    def test_routes(self):
        for key, (status, days, expected) in CASES.items():
            with self.subTest(case=key):
                self.assertEqual(route(status, days), expected)

    def test_missing_days(self):
        self.assertEqual(route("in transit", None), "VERIFY_ORDER")

    def test_review_message(self):
        self.assertEqual(customer_reply(route("in transit", 5)),
                         "You can request a refund review now. A refund still needs approval.")

    def test_unknown_route_stops(self):
        with self.assertRaises(KeyError):
            customer_reply("PAY")

    def test_delivered_overrides_delay(self):
        self.assertEqual(route("delivered", 12), "INVESTIGATE")
