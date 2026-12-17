"""Generate an invoice from a usage export.

    python -m billing invoice --usage examples/usage-2026-11.csv --account acct_1042 --plan team --period 2026-11
"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from billing.invoice import Invoice, build_invoice
from billing.plans import get_plan
from billing.usage import load_usage_csv, totals_for_account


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


def _decimal_str(value: Decimal) -> str:
    """Render a Decimal exactly as stored (no re-rounding), never in scientific notation."""
    return format(value, "f")


def render_json(invoice: Invoice) -> str:
    document = {
        "account_id": invoice.account_id,
        "plan": invoice.plan.id,
        "period": invoice.period,
        "lines": [
            {
                "description": line.description,
                "quantity": line.quantity,
                "unit_price": _decimal_str(line.unit_price),
                "amount": _decimal_str(line.amount),
            }
            for line in invoice.lines
        ],
        "subtotal": _decimal_str(invoice.subtotal),
        "tax": _decimal_str(invoice.tax),
        "total": _decimal_str(invoice.total),
    }
    return json.dumps(document, indent=2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="billing")
    sub = parser.add_subparsers(dest="command", required=True)
    invoice = sub.add_parser("invoice", help="price one account's usage for a billing period")
    invoice.add_argument("--usage", type=Path, required=True, help="usage CSV export")
    invoice.add_argument("--account", required=True)
    invoice.add_argument("--plan", required=True)
    invoice.add_argument("--period", required=True, help="billing period, YYYY-MM")
    invoice.add_argument("--tax-rate", type=Decimal, default=Decimal("0"))
    invoice.add_argument("--format", choices=("text", "json"), default="text", help="output format (default: text)")
    args = parser.parse_args(argv)

    events = load_usage_csv(args.usage)
    result = build_invoice(args.account, get_plan(args.plan), args.period, totals_for_account(events, args.account), args.tax_rate)
    print(render_json(result) if args.format == "json" else render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
