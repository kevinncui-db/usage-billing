from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from billing.plans import METRICS, Plan

CENT = Decimal("0.01")


def to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class InvoiceLine:
    description: str
    quantity: int
    unit_price: Decimal
    amount: Decimal


@dataclass
class Invoice:
    account_id: str
    plan: Plan
    period: str
    tax_rate: Decimal
    lines: list[InvoiceLine] = field(default_factory=list)

    @property
    def subtotal(self) -> Decimal:
        return to_cents(sum((line.amount for line in self.lines), Decimal("0")))

    @property
    def tax(self) -> Decimal:
        return to_cents(self.subtotal * self.tax_rate)

    @property
    def total(self) -> Decimal:
        return self.subtotal + self.tax


def build_invoice(account_id: str, plan: Plan, period: str, usage_totals: dict[str, int], tax_rate: Decimal = Decimal("0")) -> Invoice:
    """Price one account's usage for one billing period on the given plan."""
    invoice = Invoice(account_id=account_id, plan=plan, period=period, tax_rate=tax_rate)
    invoice.lines.append(InvoiceLine(f"{plan.name} plan, {period}", 1, plan.monthly_fee, plan.monthly_fee))
    for metric in METRICS:
        overage = max(0, usage_totals.get(metric, 0) - plan.included_units[metric])
        if not overage:
            continue
        description = f"{metric} over {plan.included_units[metric]:,} included"
        tiers = plan.overage_tiers.get(metric)
        if not tiers:
            unit_price = plan.overage_unit_price[metric]
            invoice.lines.append(InvoiceLine(description, overage, unit_price, to_cents(unit_price * overage)))
            continue
        remaining = overage
        for n, tier in enumerate(tiers, start=1):
            quantity = remaining if tier.up_to is None else min(remaining, tier.up_to)
            if quantity:
                invoice.lines.append(InvoiceLine(f"{description} (tier {n})", quantity, tier.unit_price, to_cents(tier.unit_price * quantity)))
            remaining -= quantity
            if not remaining:
                break
        if remaining:
            raise ValueError(f"{plan.id} {metric} overage tiers do not cover {remaining:,} units; the last tier must be unbounded")
    return invoice
