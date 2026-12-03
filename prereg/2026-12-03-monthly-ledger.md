# Pre-registration — monthly lever ledger (written before any October-2026 result of these tests)

Written 2026-12-03 (KST), committed and pushed to this public repository **before** `audit/ledger.py` is run on data
through 2026-10. The GitHub server-side push time is the timestamp (`python3 -m audit.check_prereg --github ...`).

## Question
Each month, for each NYC compost lever: did household compost tons move where the lever was applied?

## What changes from 2026-11-26
The 2026-11-26 test fixed the post window at 2026-04..09. This registration makes it **rolling**: post window =
2026-04 .. `data_through` (latest DSNY month present for all 59 districts), comparison windows = the same calendar
months 1, 2, 3 years earlier. Everything else is unchanged. A window longer than 12 months stops the run
(a new registration is then required). New data month = new ledger rows, **no code change**.

## Rows (all in `audit/ledger.py`, decision lines fixed here)
1. **fines — naive**: within-borough slope of ln(post mean / same months a year earlier) on intensity
   (violations in the post window per 1,000 residential units); 10,000 within-borough permutations, seed 20261126.
   Label: "looks harmful" if slope < 0 and p < 0.05, else "no naive signal". Shown only as the trap.
2. **fines — DiD**: same sample rule and estimator as `prereg/2026-11-26-did-placebo.md` (21-district rule: compost
   tons > 0 every month 2023-04..09), outcome = post change − pre-trend change; robustness = same with windows from May
   (intensity unchanged). Verdict line unchanged: PASS (beta > 0, p < 0.05, May beta > 0) · WEAK (beta > 0) ·
   NULL_OR_NEGATIVE.
3. **fines — same-month two-way FE**: districts with all months > 0 tons, panel 2024-10 .. `data_through`, outcome =
   household compost share of residential tons (pp), regressor = that month's violations per 1,000 units;
   300 district-cluster bootstrap draws, seed 20261125, 2.5/97.5 percentiles. "detected ±" if the interval excludes
   0, else "not detected".
4. **school collection**: districts with no school pickup in SY2024-25 and ≥ 6 months in SY2025-26 vs districts with
   no change (always on / always off); within-borough difference in ln household tons Oct–Jun; 10,000 permutations,
   seed 20261126. "detected" if p < 0.05. Window is a full school year, so it does not move until SY2026-27 ends.

## Already known before this registration (disclosed)
Computed on the frozen 2026-11-26 inputs, `--through 2026-09`: naive −0.60% (p 0.0001) · DiD +0.44% (p 0.1615),
May.. +0.62% (p 0.0660), WEAK · two-way FE through 2026-09 −0.0019 pp [−0.0257, +0.0262] · school −1.8% (p 0.7678).
Two-way FE through 2026-10 was already computed on 2026-11-25 (−0.0028 pp [−0.0267, +0.0238]).
**Not yet computed:** rows 1 and 2 with October 2026 included.

## Forecast for the data-through-2026-10 run (before running)
Row 2: PASS 15% · WEAK 50% · NULL_OR_NEGATIVE 35%. Row 3: "not detected" 85%. Row 4: identical to the above 95%.

## Known limits
21 districts for rows 1–2 (14 in Queens). Observational district data: "not detected" is not "no effect".
One added month moves rows 1–2 only a little; the value is that the same code re-runs, not that one month decides.
