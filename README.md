# usage-billing

Turns metered usage events into monthly invoices for three plans (Starter, Team, Enterprise):
a flat platform fee plus per-unit overage above each plan's included API calls, storage, and seats.

```bash
python3 -m billing invoice --usage examples/usage-2026-11.csv --account acct_1042 --plan team --period 2026-11 --tax-rate 0.0825
python3 -m unittest -q
```

For machine-readable output (used by the finance close pipeline), pass `--format json`. Money is always a
JSON string: `amount`, `subtotal`, `tax`, and `total` have exactly two decimal places, and `unit_price`
keeps the plan's own precision. `plan` is the plan id. The default `--format text` output is unchanged.

```bash
python3 -m billing invoice --usage examples/usage-2026-11.csv --account acct_1042 --plan team --period 2026-11 --tax-rate 0.0825 --format json
```

```json
{
  "account_id": "acct_1042",
  "plan": "team",
  "period": "2026-11",
  "lines": [
    {
      "description": "Team plan, 2026-11",
      "quantity": 1,
      "unit_price": "49.00",
      "amount": "49.00"
    },
    {
      "description": "api_calls over 250,000 included",
      "quantity": 73545,
      "unit_price": "0.0012",
      "amount": "88.25"
    },
    {
      "description": "storage_gb_months over 100 included",
      "quantity": 18,
      "unit_price": "0.20",
      "amount": "3.60"
    },
    {
      "description": "seats over 10 included",
      "quantity": 2,
      "unit_price": "10.00",
      "amount": "20.00"
    }
  ],
  "subtotal": "160.85",
  "tax": "13.27",
  "total": "174.12"
}
```

## How changes land

Small, well-specified changes go through the
[Software Factory](https://github.com/databricks/app-templates/tree/main/software-factory): open an
issue with the **Factory request** form (it adds the `factory` label). The factory plans the change,
implements it in a Databricks Sandbox, has a second model review the diff, and opens a pull request
that links the issue and its Omnigent session. A person reviews and merges every pull request.
