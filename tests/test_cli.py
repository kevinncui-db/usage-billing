import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from billing.__main__ import main
from billing.usage import load_usage_csv, totals_for_account

USAGE = Path(__file__).resolve().parent.parent / "examples" / "usage-2026-11.csv"
README_ARGS = ["invoice", "--usage", str(USAGE), "--account", "acct_1042", "--plan", "team", "--period", "2026-11", "--tax-rate", "0.0825"]

# Pinned from the output before --format existed; the default text output must never change.
EXPECTED_TEXT = (
    "Invoice for acct_1042 (Team, 2026-11)\n"
    "\n"
    "  Team plan, 2026-11                                1 x    49.00       49.00\n"
    "  api_calls over 250,000 included              73,545 x   0.0012       88.25\n"
    "  storage_gb_months over 100 included              18 x     0.20        3.60\n"
    "  seats over 10 included                            2 x    10.00       20.00\n"
    "\n"
    "  Subtotal                                                             160.85\n"
    "  Tax                                                                   13.27\n"
    "  Total (USD)                                                          174.12\n"
)


def run_cli(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class CliTest(unittest.TestCase):
    def test_invoice_command(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["invoice", "--usage", str(USAGE), "--account", "acct_1042", "--plan", "team", "--period", "2026-11", "--tax-rate", "0.0825"])
        self.assertEqual(code, 0)
        self.assertIn("Invoice for acct_1042 (Team, 2026-11)", out.getvalue())
        self.assertIn("174.12", out.getvalue())

    def test_default_text_output_is_unchanged(self):
        code, text = run_cli(README_ARGS)
        self.assertEqual(code, 0)
        self.assertEqual(text, EXPECTED_TEXT)

    def test_format_text_matches_default(self):
        code, text = run_cli(README_ARGS + ["--format", "text"])
        self.assertEqual(code, 0)
        self.assertEqual(text, EXPECTED_TEXT)

    def test_format_json(self):
        code, out = run_cli(README_ARGS + ["--format", "json"])
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(set(doc), {"account_id", "plan", "period", "lines", "subtotal", "tax", "total"})
        self.assertEqual(doc["account_id"], "acct_1042")
        self.assertEqual(doc["plan"], "team")
        self.assertEqual(doc["period"], "2026-11")
        self.assertEqual(doc["subtotal"], "160.85")
        self.assertEqual(doc["tax"], "13.27")
        self.assertEqual(doc["total"], "174.12")
        self.assertEqual(
            doc["lines"],
            [
                {"description": "Team plan, 2026-11", "quantity": 1, "unit_price": "49.00", "amount": "49.00"},
                {"description": "api_calls over 250,000 included", "quantity": 73545, "unit_price": "0.0012", "amount": "88.25"},
                {"description": "storage_gb_months over 100 included", "quantity": 18, "unit_price": "0.20", "amount": "3.60"},
                {"description": "seats over 10 included", "quantity": 2, "unit_price": "10.00", "amount": "20.00"},
            ],
        )
        for line in doc["lines"]:
            self.assertEqual(set(line), {"description", "quantity", "unit_price", "amount"})
            self.assertIsInstance(line["description"], str)
            self.assertIs(type(line["quantity"]), int)
            self.assertIsInstance(line["unit_price"], str)
            self.assertIsInstance(line["amount"], str)
            self.assertRegex(line["amount"], r"^-?\d+\.\d{2}$")
        for key in ("subtotal", "tax", "total"):
            self.assertIsInstance(doc[key], str)
            self.assertRegex(doc[key], r"^-?\d+\.\d{2}$")

    def test_format_json_zero_total(self):
        code, out = run_cli(["invoice", "--usage", str(USAGE), "--account", "acct_2201", "--plan", "starter", "--period", "2026-11", "--format", "json"])
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual((doc["subtotal"], doc["tax"], doc["total"]), ("0.00", "0.00", "0.00"))

    def test_format_rejects_unknown_value(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(README_ARGS + ["--format", "xml"])

    def test_totals_for_account(self):
        totals = totals_for_account(load_usage_csv(USAGE), "acct_1042")
        self.assertEqual(totals, {"api_calls": 323_545, "storage_gb_months": 118, "seats": 12})


if __name__ == "__main__":
    unittest.main()
