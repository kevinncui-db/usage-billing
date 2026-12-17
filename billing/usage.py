import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from billing.plans import METRICS

_QUANTITY = re.compile(r"\s*[0-9]+\s*", re.ASCII)


class UsageError(ValueError):
    """A usage export row is malformed. The message names the file, line and bad value."""


@dataclass(frozen=True)
class UsageEvent:
    account_id: str
    metric: str
    quantity: int
    recorded_at: str


def load_usage_csv(path: Path) -> list[UsageEvent]:
    """Read usage events from a CSV export with columns account_id, metric, quantity, recorded_at.

    Raises UsageError on the first row whose metric is not in METRICS or whose quantity is not a
    non-negative integer.
    """
    events = []
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            metric = row.get("metric") or ""
            if metric not in METRICS:
                raise UsageError(f"{path}:{reader.line_num}: metric must be one of {', '.join(METRICS)}, got '{metric}'")
            quantity = row.get("quantity") or ""
            if not _QUANTITY.fullmatch(quantity):
                raise UsageError(f"{path}:{reader.line_num}: quantity must be a non-negative integer, got '{quantity}'")
            events.append(UsageEvent(row["account_id"], metric, int(quantity), row["recorded_at"]))
    return events


def totals_for_account(events: list[UsageEvent], account_id: str) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for event in events:
        if event.account_id == account_id:
            totals[event.metric] += event.quantity
    return dict(totals)
