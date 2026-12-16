import unittest
from decimal import Decimal

from billing.invoice import build_invoice, to_cents
from billing.plans import get_plan


class InvoiceTest(unittest.TestCase):
    def test_team_plan_with_overage(self):
        invoice = build_invoice(
            "acct_1042",
            get_plan("team"),
            "2026-11",
            {"api_calls": 323_545, "storage_gb_months": 118, "seats": 12},
            tax_rate=Decimal("0.0825"),
        )
        self.assertEqual([line.amount for line in invoice.lines], [Decimal("49.00"), Decimal("88.25"), Decimal("3.60"), Decimal("20.00")])
        self.assertEqual(invoice.subtotal, Decimal("160.85"))
        self.assertEqual(invoice.tax, Decimal("13.27"))
        self.assertEqual(invoice.total, Decimal("174.12"))

    def test_usage_within_allowance_has_only_the_plan_fee(self):
        invoice = build_invoice("acct_2201", get_plan("starter"), "2026-11", {"api_calls": 8_450, "storage_gb_months": 2, "seats": 2})
        self.assertEqual(len(invoice.lines), 1)
        self.assertEqual(invoice.total, Decimal("0.00"))

    def test_unknown_plan(self):
        with self.assertRaisesRegex(KeyError, "unknown plan"):
            get_plan("platinum")

    def test_rounds_half_up_to_cents(self):
        self.assertEqual(to_cents(Decimal("0.125")), Decimal("0.13"))


if __name__ == "__main__":
    unittest.main()
