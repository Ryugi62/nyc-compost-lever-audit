# NYC compost lever audit

Pre-registered, re-runnable tests of whether New York City's compost levers (fines, school collection) move household
compost tonnage, using NYC Open Data only (no API keys). Spec: [`SPEC.md`](SPEC.md).

| Step | Command |
|---|---|
| 1. Download inputs (DSNY tonnage, OATH violations as block-month counts, PLUTO) | `python3 -m audit.fetch data` |
| 2. Compute this month's 4 ledger rows (≈1 s) and append `ledger.csv` | `python3 -m audit.ledger data` |
| 3. Check every result was published after its pre-registration | `python3 -m audit.check_prereg --github Ryugi62/nyc-compost-lever-audit` |
| Tests | `python3 -m unittest discover -s tests -t .` |

- `prereg/` — each test's design and decision line, pushed before the test is run (known prior results are listed in each file).
- `ledger.csv` — one row per lever × test × data month; `results/` — the full printout each row came from.
- `audit/core.py`, `audit/prereg.py` — pure estimation and ordering rules (no I/O); `audit/ledger.py`, `audit/fetch.py`, `audit/check_prereg.py` — I/O.
- `data/*-2023-2026.json`, `data/*-2024-10_2026-11.json` — the frozen 2026-11-26 inputs (used by the regression test).

Limits: district-level observational data — "not detected" is not "no effect". Provided as is, no warranty.
