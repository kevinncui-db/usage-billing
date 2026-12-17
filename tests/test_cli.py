import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from billing.__main__ import main
from billing.usage import load_usage_csv, totals_for_account

USAGE = Path(__file__).resolve().parent.parent / "examples" / "usage-2026-11.csv"

# Default text output for this command before tiered pricing; must stay byte-for-byte identical.
TEAM_BASELINE = (
    'Invoice for acct_1042 (Team, 2026-11)\n'
    '\n'
    '  Team plan, 2026-11                                1 x    49.00       49.00\n'
    '  api_calls over 250,000 included              73,545 x   0.0012       88.25\n'
    '  storage_gb_months over 100 included              18 x     0.20        3.60\n'
    '  seats over 10 included                            2 x    10.00       20.00\n'
    '\n'
    '  Subtotal                                                             160.85\n'
    '  Tax                                                                   13.27\n'
    '  Total (USD)                                                          174.12\n'
)


class CliTest(unittest.TestCase):
    def test_invoice_command(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["invoice", "--usage", str(USAGE), "--account", "acct_1042", "--plan", "team", "--period", "2026-11", "--tax-rate", "0.0825"])
        self.assertEqual(code, 0)
        self.assertIn("Invoice for acct_1042 (Team, 2026-11)", out.getvalue())
        self.assertIn("174.12", out.getvalue())

    def test_team_invoice_matches_baseline_text(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["invoice", "--usage", str(USAGE), "--account", "acct_1042", "--plan", "team", "--period", "2026-11", "--tax-rate", "0.0825"])
        self.assertEqual(out.getvalue(), TEAM_BASELINE)

    def test_enterprise_invoice_shows_tier_lines(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["invoice", "--usage", str(USAGE), "--account", "acct_3307", "--plan", "enterprise", "--period", "2026-11"])
        text = out.getvalue()
        self.assertIn("  api_calls over 5,000,000 included (tier 1)  1,000,000 x   0.0008      800.00\n", text)
        self.assertIn("  api_calls over 5,000,000 included (tier 2)    120,000 x   0.0005       60.00\n", text)

    def test_totals_for_account(self):
        totals = totals_for_account(load_usage_csv(USAGE), "acct_1042")
        self.assertEqual(totals, {"api_calls": 323_545, "storage_gb_months": 118, "seats": 12})


if __name__ == "__main__":
    unittest.main()
