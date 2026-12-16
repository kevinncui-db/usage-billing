# usage-billing

Instructions for coding agents working in this repository, including the Software Factory.

## What this is

`billing/` turns metered usage events (API calls, storage, seats) into monthly invoices. Finance runs
`python -m billing invoice` at month close, and the invoices go to customers, so correctness matters
more than cleverness.

## Rules

- Python 3.11+, standard library only. Do not add dependencies.
- Money is always `decimal.Decimal`, never `float`. Round only through `billing.invoice.to_cents`
  (half up, to the cent).
- Plans live in `billing/plans.py`. Do not change existing prices or allowances unless the issue says to.
- CLI changes must keep the default text output byte-for-byte the same unless the issue asks otherwise.
- Add or update a test in `tests/` for every behavior change.

## Checks

Run before every commit. Both must pass:

```bash
python3 -m unittest -q
python3 -m compileall -q billing
```
