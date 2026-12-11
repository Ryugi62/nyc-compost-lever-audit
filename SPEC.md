# SPEC — NYC compost lever audit, monthly ledger

## Purpose
Keep one public, append-only ledger that answers, each month: *did each NYC compost lever move household compost tons
where it was applied?* Every test is pre-registered (pushed to GitHub) before it is run, and re-runs on new data with
no code change.

## Ubiquitous language
- **district** — NYC community district (e.g. `401` = Queens CD 1). 59 districts.
- **lever** — a city action: `fines` (OATH organics violations), `school_collection` (DSNY school compost pickup start).
- **intensity** — organics violations per 1,000 residential units (PLUTO `unitsres`).
- **data_through** — latest month present for all 59 districts in DSNY monthly tonnage.
- **post window** — 2026-04 .. data_through (≤ 12 months). **comparison windows** — same calendar months 1, 2, 3 years earlier.
- **ledger row** — `run_date, data_through, lever, test, n, effect, uncertainty, verdict, prereg, result` (result = the results/ file the row was printed to).
- **pre-registration** — a file in `prereg/` whose first push precedes the first push of the result it governs.
- **brief** — a static 1-page HTML Council budget brief (`docs/index.html`) generated directly from `ledger.csv` (no JS frameworks, no API keys, $0 static hosting) so non-technical City Council staff can read the latest verdict without cloning the repo.

## Success conditions (numbers)
1. `python3 -m audit.fetch data` pulls all three inputs from NYC Open Data with no API key.
2. `python3 -m audit.ledger data` writes 4 ledger rows in ≤ 5 s on a laptop (excluding download).
3. A new DSNY month changes `data_through` and the rows with **zero code change**.
4. `python3 -m audit.check_prereg` exits 0 only if, for every ledger row, the prereg file was committed before the
   result file (git), and with `--github`, pushed before it (GitHub repo activity API, server time — includes the branch-creation push).
5. ≥ 10 unit tests pass: `python3 -m unittest discover -s tests -t .`
6. `python3 -m audit.brief` generates `docs/index.html` from `ledger.csv` in ≤ 1 s with every latest-month verdict and zero hand-typed numbers; `check_claims` checks `docs/index.html` alongside `SUBMISSION.md`.

## Behaviour (Given / When / Then)
- Given DSNY rows through 2026-10 for all districts, When the ledger runs, Then `data_through = 2026-10` and the
  post window is 2026-04..2026-10.
- Given one district is missing the newest month, When the ledger runs, Then `data_through` is the previous month.
- Given a post window longer than 12 months, When windows are built, Then it raises (a new pre-registration is needed).
- Given a ledger already holding rows for the same `data_through`, When the ledger runs again, Then no duplicate rows.
- Given a result committed before its pre-registration, When `check_prereg` runs, Then it exits 1 and names the row.
- Given ledger rows spanning multiple `data_through` months, When `render_brief(rows)` runs, Then the primary table shows only the latest `data_through` month, includes the analyst decision rule and MDE limits, and escapes HTML characters.

## Non-goals
No interactive web app or JS dashboard, no causal claim beyond each test's decision line, no per-address data (block-month counts only),
no model training, no paid or keyed APIs.
