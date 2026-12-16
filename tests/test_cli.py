import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from billing.__main__ import main
from billing.usage import load_usage_csv, totals_for_account

USAGE = Path(__file__).resolve().parent.parent / "examples" / "usage-2026-11.csv"


class CliTest(unittest.TestCase):
    def test_invoice_command(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["invoice", "--usage", str(USAGE), "--account", "acct_1042", "--plan", "team", "--period", "2026-11", "--tax-rate", "0.0825"])
        self.assertEqual(code, 0)
        self.assertIn("Invoice for acct_1042 (Team, 2026-11)", out.getvalue())
        self.assertIn("174.12", out.getvalue())

    def test_totals_for_account(self):
        totals = totals_for_account(load_usage_csv(USAGE), "acct_1042")
        self.assertEqual(totals, {"api_calls": 323_545, "storage_gb_months": 118, "seats": 12})


if __name__ == "__main__":
    unittest.main()
