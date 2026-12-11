# Lever Audit — do NYC's compost fines and school pickups actually move tons?

**A public, append-only ledger that re-tests each New York City compost lever (a city policy: fines, school pickup)
against district household-compost tonnage every month. Each test's decision line is pushed to GitHub before the run;
values already known at registration time are listed in the pre-registration itself.**

## Theme paragraph — the waste problem and how we measure whether it worked

**Problem:** food and yard waste that New Yorkers put in the trash instead of the brown bin. Organics are about 36% of
the city's residential waste stream, yet organics collections were 2.4% of residential waste collected in 2025 (city
Independent Budget Office, April 2026); most trash is exported to other states at more than $500 million a year. In
2026 the city leaned on two levers: fines resumed (46,683 compost violations April–October 2026, vs 4,508 in the same
months of 2025; NYC Open Data, OATH hearings) and school compost pickup started in 7 more districts. **The finding in
one line:** a naive year-over-year view says fines *cut* compost (p 0.0007); remove each district's own trend and the
sign flips. **Measure:** for fines, a difference-in-differences on DSNY household compost tons per community district —
each district's 2023→24 change subtracted, permutation p-value — with the pass line pushed to GitHub before the run.
A lever "worked" only if that line is met (effect > 0, p < 0.05, and still > 0 when April is dropped). Today, with
data through 2026-10: **not met** — no evidence yet that more fines bought more compost (+0.51%, p 0.104, 21
districts). Unlike the IBO's citywide trend or Baruch's participation rates, this tests tons per district against a
line fixed in advance. **Our project works** if one Council or community-board budget document cites a ledger verdict
by the Council's response to the FY2028 preliminary budget (spring 2027), checked in public records.

## Inspiration

On June 4, 2026, the Sanitation Commissioner told the City Council's Finance and Sanitation committees that summonses,
"coupled with our outreach and education programs — is often the best way to boost participation." The IBO report
says "resuming fines is likely an effective way to encourage organics diversion," while the organics processing
budget falls from $24 million in FY2026 to $19 million a year from 2027. The FY2028 Manhattan borough budget
consultation with DSNY lists, as agenda item 6, *"What funding is needed to expand composting enforcement services to
meet citywide demand?"* Samantha MacBride's capture-rate reports already correlate ticketing with participation
across districts; we found no test that removes each district's own trend from tons and fixes the pass line in
advance (searched: IBO, DSNY reports and testimony, Baruch reports, academic search). The Mayor's FY2028 preliminary
budget is due January 2027 under the City Charter. Our first reader is the Council Sanitation Committee's budget
analyst; nobody has used the ledger yet.

## What it does

| Lever (NYC, 2026) | Test | Effect on household compost tons | Verdict |
|---|---|---|---|
| Fines — naive year-over-year (row 1) | harder-fined vs less-fined districts, vs a year before | -0.48% per 1 violation/1,000 homes (p 0.0007) | looks harmful |
| Fines — own trend removed (pre-registered) | DiD, 21 districts | +0.51% (p 0.104) · robustness from May, sign only: +0.67% (p 0.047), not a pass | WEAK — not met |
| Fines — same month | 59 districts × 25 months, two-way fixed effects | -0.003 pp share, 95% CI [-0.027, +0.024] | not detected |
| School compost pickup starts | 7 districts vs 40 same-borough controls, one school year | -1.8% (p 0.77) | not detected |

Units: fines rows 1–2 use violations per 1,000 residential units summed over April–October 2026 (7 months); row 3 uses
the same month's violations. The 21-district sample (registered 2026-11-26) is every district with compost tons above
zero in each month of April–September 2023. School row hypothesis: a school pickup teaches families the bin, so
household tons rise; it is a same-borough permutation contrast, not a DiD.

**In tons.** At the sample's median intensity (11.8 violations per 1,000 homes), +0.51% is about +6%, or 12 tons a
month for the median district. The smallest effect this sample could detect is about +10% (21 tons a month).

**The trap it catches.** Row 1 says fines *reduced* compost (p 0.0007). Remove each district's own trend and the sign
flips. In 2023→24, before the 2026 fines, the same districts already showed the same negative slope (-1.03%, p 0.011):
fines went to districts that were already falling. That is a selection warning, not a proven mechanism.

**Decision rule for the analyst.** Pre-registered line met → keep funding the lever and re-test monthly.
"Not detected" (today: fines, school pickup) → no evidence yet that more of it buys tons; detectability comes from
more districts, not more months, so expand it district by district in a way the next audit can measure, not as a
citywide increase. Negative after trend removal → flag for review before the next budget.

## How we built it

Python standard library only, no API keys, $0 running cost. `audit/fetch.py` pulls three NYC Open Data sets: DSNY
monthly tonnage (`resorganicstons`, brown-bin household organics), OATH violations aggregated to tax block × month (no
addresses), and PLUTO residential units; 99.9% of violations match a community district. `audit/core.py` holds the
estimators (pure functions); `audit/ledger.py` finds the latest month present for all 59 districts (now 2026-10), rolls
the post window to it, and appends rows to `ledger.csv` in about 1 s. `audit/check_prereg.py` asks GitHub's repository
activity API for server-side push times and fails if any result was pushed before its pre-registration.
`audit/check_claims.py` recomputes every number in this write-up from the ledger and the bundled inputs and fails on
any difference. `audit/brief.py` generates a 1-page printable HTML Council budget brief (`docs/index.html`, hosted at
`https://ryugi62.github.io/nyc-compost-lever-audit/`) directly from `ledger.csv` so non-technical Council staff can read
the verdicts without cloning the repo. 33 tests.

## Challenges

- The first estimate looked like a finding (p 0.0007); after removing each district's trend the sign reversed, so it
  cannot be read as harm.
- GitHub's public events API omitted the branch-creation push and lagged by hours, so the order check moved to the
  repository activity API.
- One combined OATH query never returned; month-by-month queries take about 26 s each.

## Accomplishments

- Two pre-registrations, each pushed before its result (GitHub activity API push timestamps: 26 min ahead for the 11/26
  run; 9h 54m ahead of the result push — 2.5 hours ahead of the local calculation timestamp — for the 12/03 monthly
  ledger), checked by `python3 -m audit.check_prereg --github Ryugi62/nyc-compost-lever-audit` → OK.
- Written forecasts for the October run: row 2 WEAK (50%), row 3 not detected (85%), row 4 unchanged (95%) — all three
  matched. Three forecasts are a calibration log, not a skill claim.

## What we learned

"Not detected" is not "no effect": with 21 districts the minimum detectable effect at 80% power is about
+0.9% per 1 violation/1,000 homes (2.8 × the standard error implied by the permutation p under a normal
approximation — an after-the-fact figure, not an advance power calculation). For school pickup with 7 districts it is
about 17%. Saying that out loud is part of the result.

## What's next

1. Re-run each monthly DSNY release and publish its ledger row within 10 days, with no code change.
2. Target: the citation above by spring 2027, checked against public records, not self-report.
3. Who pays: nobody needs to — the ledger is free and public and costs $0 to run. Its barrier is time: 2
   pre-registrations are already pushed before their results, and a copy started later begins with 0 forecasts made
   before the outcome was known; a pre-registration cannot be back-dated.

## Already exists

| Already exists | What it does | What we add |
|---|---|---|
| IBO compost report (Apr 2026) | city-wide trends; recommends fines | a district test per lever, pre-registered |
| Samantha MacBride (Baruch) capture-rate reports | ticketing vs participation across districts | each district's own trend removed, a fixed pass line, a public push-time order check |
| NYC Open Data DSNY tonnage | raw monthly data | a monthly verdict with a fixed pass line |
| UChicago EPA inspection targeting | ML to pick facilities to inspect | not where to inspect — whether the lever worked |

## Try it (no keys)

```
git clone https://github.com/Ryugi62/nyc-compost-lever-audit && cd nyc-compost-lever-audit
python3 -m audit.ledger data --no-write     # 4 rows from the bundled inputs, about 1 s
python3 -m audit.brief                      # regenerates the 1-page HTML brief (docs/index.html)
python3 -m audit.check_claims               # every number above (and in docs/index.html), recomputed
python3 -m unittest discover -s tests -t .  # 33 tests
```

**Limits.** District-level observational data. Rows 1–2 use 21 districts (14 in Queens; one Bronx district has no
same-borough contrast, so 20 carry the slope), and 2023 was the rollout year for some of them. The comparison year
2025 was not fine-free: most of its 4,508 violations came in April 2025, which is why the robustness check drops
April. One more month moves the estimates only a little; the value is that the same code re-runs and the pass line
cannot move.
