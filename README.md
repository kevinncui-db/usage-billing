# usage-billing

Turns metered usage events into monthly invoices for three plans (Starter, Team, Enterprise):
a flat platform fee plus per-unit overage above each plan's included API calls, storage, and seats.
Overage can be priced in tiers per metric (Enterprise API calls: first 1,000,000 over the allowance
at $0.0008, the rest at $0.0005); untiered metrics use a single flat overage price.

```bash
python3 -m billing invoice --usage examples/usage-2026-11.csv --account acct_1042 --plan team --period 2026-11 --tax-rate 0.0825
python3 -m unittest -q
```

## How changes land

Small, well-specified changes go through the
[Software Factory](https://github.com/databricks/app-templates/tree/main/software-factory): open an
issue with the **Factory request** form (it adds the `factory` label). The factory plans the change,
implements it in a Databricks Sandbox, has a second model review the diff, and opens a pull request
that links the issue and its Omnigent session. A person reviews and merges every pull request.
