import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from billing.__main__ import main
from billing.usage import UsageError, UsageEvent, load_usage_csv

HEADER = "account_id,metric,quantity,recorded_at\n"
GOOD = "acct_1,api_calls,100,2026-11-01T00:00:00Z\n"
QUANTITY = "quantity must be a non-negative integer"
METRIC = "metric must be one of api_calls, storage_gb_months, seats"


class LoadUsageCsvTest(unittest.TestCase):
    def write(self, body: str) -> Path:
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
        with handle:
            handle.write(HEADER + body)
        self.addCleanup(os.unlink, handle.name)
        return Path(handle.name)

    def assertRejected(self, body: str, message: str) -> None:
        path = self.write(body)
        with self.assertRaises(UsageError) as ctx:
            load_usage_csv(path)
        self.assertEqual(str(ctx.exception), f"{path}:{message}")

    def test_negative_quantity(self):
        self.assertRejected(GOOD + GOOD + "acct_1,api_calls,-40,2026-11-02T00:00:00Z\n", f"4: {QUANTITY}, got '-40'")

    def test_decimal_quantity(self):
        self.assertRejected(GOOD + "acct_1,seats,12.5,2026-11-02T00:00:00Z\n", f"3: {QUANTITY}, got '12.5'")

    def test_other_non_integer_quantities(self):
        for value in ["abc", "1e3", "+5", "٣"]:
            with self.subTest(value=value):
                self.assertRejected(GOOD + f"acct_1,seats,{value},2026-11-02T00:00:00Z\n", f"3: {QUANTITY}, got '{value}'")

    def test_empty_quantity(self):
        self.assertRejected(GOOD + GOOD + "acct_1,seats,,2026-11-02T00:00:00Z\n", f"4: {QUANTITY}, got ''")

    def test_whitespace_quantity(self):
        self.assertRejected(GOOD + "acct_1,seats,   ,2026-11-02T00:00:00Z\n", f"3: {QUANTITY}, got '   '")

    def test_missing_quantity_column(self):
        path = Path(tempfile.mkdtemp()) / "usage.csv"
        self.addCleanup(os.rmdir, path.parent)
        self.addCleanup(os.unlink, path)
        path.write_text("account_id,metric,recorded_at\nacct_1,seats,2026-11-02T00:00:00Z\n")
        with self.assertRaises(UsageError) as ctx:
            load_usage_csv(path)
        self.assertEqual(str(ctx.exception), f"{path}:2: {QUANTITY}, got ''")

    def test_unknown_metric(self):
        self.assertRejected(GOOD + "acct_1,gpu_hours,5,2026-11-02T00:00:00Z\n", f"3: {METRIC}, got 'gpu_hours'")

    def test_empty_metric(self):
        self.assertRejected(GOOD + GOOD + GOOD + "acct_1,,5,2026-11-02T00:00:00Z\n", f"5: {METRIC}, got ''")

    def test_metric_checked_before_quantity(self):
        self.assertRejected(GOOD + "acct_1,gpu_hours,-1,2026-11-02T00:00:00Z\n", f"3: {METRIC}, got 'gpu_hours'")

    def test_first_bad_row_wins(self):
        body = GOOD + "acct_1,seats,1.5,x\n" + "acct_1,gpu_hours,1,x\n"
        self.assertRejected(body, f"3: {QUANTITY}, got '1.5'")

    def test_valid_rows_load_unchanged(self):
        path = self.write(GOOD + "acct_2,seats, 7 ,2026-11-02T00:00:00Z\n")
        self.assertEqual(
            load_usage_csv(path),
            [
                UsageEvent("acct_1", "api_calls", 100, "2026-11-01T00:00:00Z"),
                UsageEvent("acct_2", "seats", 7, "2026-11-02T00:00:00Z"),
            ],
        )


class CliUsageErrorTest(unittest.TestCase):
    def test_cli_reports_usage_error(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
        with handle:
            handle.write(HEADER + GOOD + "acct_1,api_calls,-40,2026-11-02T00:00:00Z\n")
        self.addCleanup(os.unlink, handle.name)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["invoice", "--usage", handle.name, "--account", "acct_1", "--plan", "team", "--period", "2026-11"])
        self.assertEqual(code, 2)
        self.assertEqual(err.getvalue(), f"{handle.name}:3: {QUANTITY}, got '-40'\n")
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
