from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class OverageTier:
    """One band of overage pricing: up to `up_to` overage units (None = unbounded) at `unit_price` each."""

    up_to: int | None
    unit_price: Decimal


@dataclass(frozen=True)
class Plan:
    """A price plan: a flat monthly fee plus per-unit overage above each included allowance."""

    id: str
    name: str
    monthly_fee: Decimal
    included_units: dict[str, int]
    overage_unit_price: dict[str, Decimal]
    # Metrics listed here are priced by tier instead of the flat overage_unit_price.
    overage_tiers: dict[str, tuple[OverageTier, ...]] = field(default_factory=dict)


METRICS = ("api_calls", "storage_gb_months", "seats")

PLANS: dict[str, Plan] = {
    plan.id: plan
    for plan in [
        Plan(
            id="starter",
            name="Starter",
            monthly_fee=Decimal("0.00"),
            included_units={"api_calls": 10_000, "storage_gb_months": 5, "seats": 3},
            overage_unit_price={"api_calls": Decimal("0.0020"), "storage_gb_months": Decimal("0.25"), "seats": Decimal("12.00")},
        ),
        Plan(
            id="team",
            name="Team",
            monthly_fee=Decimal("49.00"),
            included_units={"api_calls": 250_000, "storage_gb_months": 100, "seats": 10},
            overage_unit_price={"api_calls": Decimal("0.0012"), "storage_gb_months": Decimal("0.20"), "seats": Decimal("10.00")},
        ),
        Plan(
            id="enterprise",
            name="Enterprise",
            monthly_fee=Decimal("499.00"),
            included_units={"api_calls": 5_000_000, "storage_gb_months": 2_000, "seats": 100},
            overage_unit_price={"api_calls": Decimal("0.0008"), "storage_gb_months": Decimal("0.15"), "seats": Decimal("8.00")},
            overage_tiers={
                "api_calls": (
                    OverageTier(up_to=1_000_000, unit_price=Decimal("0.0008")),
                    OverageTier(up_to=None, unit_price=Decimal("0.0005")),
                ),
            },
        ),
    ]
}


def get_plan(plan_id: str) -> Plan:
    try:
        return PLANS[plan_id]
    except KeyError:
        raise KeyError(f"unknown plan {plan_id!r}; expected one of {', '.join(PLANS)}") from None
