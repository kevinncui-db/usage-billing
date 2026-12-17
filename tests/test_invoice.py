import unittest
from decimal import Decimal

from billing.invoice import build_invoice, to_cents
from billing.plans import OverageTier, Plan, get_plan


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


def enterprise_api_lines(api_calls: int):
    invoice = build_invoice("acct_e", get_plan("enterprise"), "2026-11", {"api_calls": api_calls, "storage_gb_months": 0, "seats": 0})
    return [(line.description, line.quantity, line.unit_price, line.amount) for line in invoice.lines if line.description.startswith("api_calls")]


TIER_1 = "api_calls over 5,000,000 included (tier 1)"
TIER_2 = "api_calls over 5,000,000 included (tier 2)"


class TieredOverageTest(unittest.TestCase):
    def test_at_allowance_has_no_overage_line(self):
        self.assertEqual(enterprise_api_lines(5_000_000), [])

    def test_one_unit_over_is_tier_1_only(self):
        self.assertEqual(enterprise_api_lines(5_000_001), [(TIER_1, 1, Decimal("0.0008"), Decimal("0.00"))])

    def test_tier_1_full_has_no_tier_2_line(self):
        self.assertEqual(enterprise_api_lines(6_000_000), [(TIER_1, 1_000_000, Decimal("0.0008"), Decimal("800.00"))])

    def test_one_unit_into_tier_2(self):
        self.assertEqual(
            enterprise_api_lines(6_000_001),
            [(TIER_1, 1_000_000, Decimal("0.0008"), Decimal("800.00")), (TIER_2, 1, Decimal("0.0005"), Decimal("0.00"))],
        )

    def test_acct_3307_enterprise(self):
        invoice = build_invoice("acct_3307", get_plan("enterprise"), "2026-11", {"api_calls": 6_120_000, "storage_gb_months": 1_840, "seats": 96})
        self.assertEqual(
            [(line.description, line.quantity, line.unit_price, line.amount) for line in invoice.lines],
            [
                ("Enterprise plan, 2026-11", 1, Decimal("499.00"), Decimal("499.00")),
                (TIER_1, 1_000_000, Decimal("0.0008"), Decimal("800.00")),
                (TIER_2, 120_000, Decimal("0.0005"), Decimal("60.00")),
            ],
        )
        self.assertEqual(invoice.subtotal, Decimal("1359.00"))

    def test_untiered_metrics_keep_single_flat_line(self):
        enterprise = build_invoice("acct_e", get_plan("enterprise"), "2026-11", {"api_calls": 0, "storage_gb_months": 2_010, "seats": 0})
        self.assertEqual(
            [(line.description, line.quantity, line.unit_price, line.amount) for line in enterprise.lines[1:]],
            [("storage_gb_months over 2,000 included", 10, Decimal("0.15"), Decimal("1.50"))],
        )
        team = build_invoice("acct_t", get_plan("team"), "2026-11", {"api_calls": 323_545, "storage_gb_months": 0, "seats": 0})
        self.assertEqual(
            [(line.description, line.quantity, line.unit_price, line.amount) for line in team.lines[1:]],
            [("api_calls over 250,000 included", 73_545, Decimal("0.0012"), Decimal("88.25"))],
        )

    def test_plan_without_tiers_field_still_constructs(self):
        plan = Plan(id="x", name="X", monthly_fee=Decimal("0"), included_units={}, overage_unit_price={})
        self.assertEqual(plan.overage_tiers, {})

    def test_bounded_last_tier_that_runs_out_raises(self):
        plan = Plan(
            id="x", name="X", monthly_fee=Decimal("0"),
            included_units={"api_calls": 0, "storage_gb_months": 0, "seats": 0},
            overage_unit_price={"api_calls": Decimal("1"), "storage_gb_months": Decimal("1"), "seats": Decimal("1")},
            overage_tiers={"api_calls": (OverageTier(up_to=10, unit_price=Decimal("1")),)},
        )
        with self.assertRaisesRegex(ValueError, "do not cover 5 units"):
            build_invoice("acct_x", plan, "2026-11", {"api_calls": 15})


if __name__ == "__main__":
    unittest.main()
