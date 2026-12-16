import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class UsageEvent:
    account_id: str
    metric: str
    quantity: int
    recorded_at: str


def load_usage_csv(path: Path) -> list[UsageEvent]:
    """Read usage events from a CSV export with columns account_id, metric, quantity, recorded_at."""
    with path.open(newline="") as handle:
        return [
            UsageEvent(row["account_id"], row["metric"], int(row["quantity"]), row["recorded_at"])
            for row in csv.DictReader(handle)
        ]


def totals_for_account(events: list[UsageEvent], account_id: str) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for event in events:
        if event.account_id == account_id:
            totals[event.metric] += event.quantity
    return dict(totals)
