"""Generate an invoice from a usage export.

    python -m billing invoice --usage examples/usage-2026-11.csv --account acct_1042 --plan team --period 2026-11
"""

import argparse
import sys
from decimal import Decimal
from pathlib import Path

from billing.invoice import Invoice, build_invoice
from billing.plans import get_plan
from billing.usage import UsageError, load_usage_csv, totals_for_account


def render_text(invoice: Invoice) -> str:
    rows = [f"Invoice for {invoice.account_id} ({invoice.plan.name}, {invoice.period})", ""]
    for line in invoice.lines:
        rows.append(f"  {line.description:<40} {line.quantity:>10,} x {line.unit_price:>8}  {line.amount:>10}")
    rows += [
        "",
        f"  {'Subtotal':<64} {invoice.subtotal:>10}",
        f"  {'Tax':<64} {invoice.tax:>10}",
        f"  {'Total (USD)':<64} {invoice.total:>10}",
    ]
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="billing")
    sub = parser.add_subparsers(dest="command", required=True)
    invoice = sub.add_parser("invoice", help="price one account's usage for a billing period")
    invoice.add_argument("--usage", type=Path, required=True, help="usage CSV export")
    invoice.add_argument("--account", required=True)
    invoice.add_argument("--plan", required=True)
    invoice.add_argument("--period", required=True, help="billing period, YYYY-MM")
    invoice.add_argument("--tax-rate", type=Decimal, default=Decimal("0"))
    args = parser.parse_args(argv)

    try:
        events = load_usage_csv(args.usage)
    except UsageError as err:
        print(err, file=sys.stderr)
        return 2
    result = build_invoice(args.account, get_plan(args.plan), args.period, totals_for_account(events, args.account), args.tax_rate)
    print(render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
