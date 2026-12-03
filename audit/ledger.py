"""Monthly lever ledger (pre-registration: prereg/2026-12-03-monthly-ledger.md).
Usage: python3 -m audit.ledger [data_dir] [--through YYYY-MM] [--no-write]
Reads the cached NYC Open Data inputs, computes the 4 registered rows for the latest month common to all
districts, prints them, writes results/<run_date>-ledger-through-<month>.txt and appends ledger.csv."""
import csv
import datetime as dt
import gzip
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict, namedtuple

from audit.core import (did_outcome, interval_verdict, latest_common_month, log_change, months, rolling_windows,
                        school_groups, school_perm, twfe_bootstrap, verdict, within_slope_perm)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = "prereg/2026-12-03-monthly-ledger.md"
FIELDS = ["run_date", "data_through", "lever", "test", "n", "effect", "uncertainty", "verdict", "prereg", "result"]
NAMES = {"dsny": ["dsny-monthly.json", "dsny-2023-2026.json"],
         "oath": ["oath-organics-blk-month.json", "oath-organic-blk-month-2024-10_2026-11.json"],
         "pluto": ["pluto-blk-cd.json.gz"]}
BM = {"BROOKLYN": "BK", "BRONX": "BX", "MANHATTAN": "MN", "QUEENS": "QN", "STATEN IS": "SI", "STATEN ISLAND": "SI"}
Inputs = namedtuple("Inputs", "org tot school boro units vio")


def _open(d, key, names):
    cands = [names[key]] if names else NAMES[key]
    for n in cands:
        p = os.path.join(d, n)
        if os.path.exists(p):
            with (gzip.open(p, "rt") if p.endswith(".gz") else open(p)) as f:
                return json.load(f)
    raise FileNotFoundError(f"{key}: none of {cands} in {d}")


def load_inputs(d, names=None):
    org, tot, school, boro = defaultdict(dict), defaultdict(dict), defaultdict(dict), {}
    for r in _open(d, "dsny", names):
        cd = str(int(r["borough_id"])) + r["communitydistrict"].zfill(2)
        m = r["month"].replace(" / ", "-")
        f = lambda k: float(r.get(k) or 0)
        org[cd][m] = f("resorganicstons")
        school[cd][m] = f("schoolorganictons")
        tot[cd][m] = f("refusetonscollected") + f("papertonscollected") + f("mgptonscollected") + org[cd][m]
        boro[cd] = r["borough"]
    best, units = {}, Counter()
    for r in _open(d, "pluto", names):
        try:
            k, n, cd = (r["borough"], int(r["block"])), int(r["n"]), r["cd"]
        except (KeyError, ValueError, TypeError):
            continue
        if k not in best or n > best[k][1]:
            best[k] = (cd, n)
        try:
            units[cd] += float(r.get("u") or 0)
        except ValueError:
            pass
    vio = Counter()
    for r in _open(d, "oath", names):
        try:
            k = (BM.get(r.get("b", "")), int(r.get("blk") or -1))
        except ValueError:
            continue
        cd = best.get(k, (None,))[0]
        if cd:
            vio[(cd, r["m"][:7])] += int(r["n"])
    return Inputs(org, tot, school, boro, units, vio)


def pct(b):
    return 100 * (math.exp(b) - 1)


def fines_sample(inp, L, post):
    """Registered 21-district rule (compost tons > 0 every month 2023-04..09) and fine intensity
    (violations in the post window per 1,000 residential units)."""
    base = months(2023, 4, 6)
    sample = sorted(c for c in inp.org if inp.units.get(c, 0) > 0 and L in inp.tot[c]
                    and all(inp.org[c].get(m, 0) > 0 for m in base))
    return sample, {c: 1000 * sum(inp.vio[(c, m)] for m in post) / inp.units[c] for c in sample}


def compute(inp, through=None):
    L = through or latest_common_month(inp.tot)
    W, W5 = rolling_windows("2026-04", L), rolling_windows("2026-05", L)
    sample, x = fines_sample(inp, L, W[0])
    grp = {c: inp.boro[c] for c in sample}
    rows, log = [], [f"data_through {L} · post window {W[0][0]}..{W[0][-1]} · sample {len(sample)} districts"]

    naive = {c: log_change(inp.org[c], W[1], W[0]) for c in sample}
    b0, p0 = within_slope_perm(grp, x, naive)
    rows.append(("fines", "naive post vs year before", len(sample), f"{pct(b0):+.2f}% per 1 violation/1,000 units",
                 f"p {p0:.4f}", "looks harmful" if b0 < 0 and p0 < 0.05 else "no naive signal"))

    did = {c: did_outcome(inp.org[c], W[3], W[2], W[1], W[0]) for c in sample}
    did5 = {c: did_outcome(inp.org[c], W5[3], W5[2], W5[1], W5[0]) for c in sample}
    b1, p1 = within_slope_perm(grp, x, did)
    b2, p2 = within_slope_perm(grp, x, did5)  # intensity stays Apr.. (as registered 2026-11-26)
    rows.append(("fines", "DiD own pre-trend removed, placebo year", len(sample),
                 f"{pct(b1):+.2f}% per 1 violation/1,000 units", f"p {p1:.4f} · May.. {pct(b2):+.2f}% p {p2:.4f}",
                 verdict(b1, p1, b2)))

    pm = [m for m in months(2024, 10, 40) if m <= L]
    cds = sorted(c for c in inp.units if inp.units[c] > 0 and c in inp.tot
                 and all(inp.tot[c].get(m, 0) > 0 for m in pm))
    yv = {(c, m): 100 * inp.org[c][m] / inp.tot[c][m] for c in cds for m in pm}
    xv = {(c, m): 1000 * inp.vio[(c, m)] / inp.units[c] for c in cds for m in pm}
    e, lo, hi = twfe_bootstrap(cds, pm, yv, xv)
    rows.append(("fines", f"same-month two-way FE {pm[0]}..{pm[-1]}", len(cds),
                 f"{e:+.4f} pp compost share per 1 violation/1,000 units", f"95% CI [{lo:+.4f}, {hi:+.4f}]",
                 interval_verdict(lo, hi)))

    sy1 = ["2024-09", "2024-10", "2024-11", "2024-12"] + months(2025, 1, 6)
    sy2 = ["2025-09", "2025-10", "2025-11", "2025-12"] + months(2026, 1, 6)
    g = school_groups(inp.school, sy1, sy2)

    def chg(c):
        a = sum(inp.org[c].get(m, 0) for m in sy1[1:]) / 9
        b = sum(inp.org[c].get(m, 0) for m in sy2[1:]) / 9
        return math.log(b / a) if a > 0 and b > 0 else None
    S = {c: chg(c) for c in g if g[c] in ("ON", "STAY-ON", "STAY-OFF") and chg(c) is not None}
    T = {c for c in S if g[c] == "ON"}
    es, ps = school_perm(S, inp.boro, T)
    rows.append(("school_collection", "pickup start SY2025-26 vs same-borough controls", len(T),
                 f"{pct(es):+.1f}% household compost tons (Oct-Jun)", f"p {ps:.4f} vs {len(S) - len(T)} controls",
                 "detected" if ps < 0.05 else "not detected"))
    return L, rows, log


def append_ledger(path, rows):
    have = set()
    if os.path.exists(path):
        with open(path) as f:
            have = {(r["data_through"], r["lever"], r["test"]) for r in csv.DictReader(f)}
    new = [r for r in rows if (r["data_through"], r["lever"], r["test"]) not in have]
    first = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if first:
            w.writeheader()
        for r in new:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    return len(new)


def main(argv):
    t0 = time.time()
    d = next((a for a in argv if not a.startswith("--") and not a[:4].isdigit()), "data")
    through = argv[argv.index("--through") + 1] if "--through" in argv else None
    L, rows, log = compute(load_inputs(d), through)
    run_date = dt.date.today().isoformat()
    result = f"results/{run_date}-ledger-through-{L}.txt"
    lines = log + [f"{r[0]} | {r[1]} | n {r[2]} | {r[3]} | {r[4]} | {r[5]}" for r in rows]
    lines.append(f"elapsed {time.time() - t0:.2f} s (excluding download)")
    print("\n".join(lines))
    if "--no-write" in argv:
        return 0
    with open(os.path.join(REPO, result), "w") as f:
        f.write(f"# Ledger run {run_date} · pre-registration {PREREG}\n" + "\n".join(lines) + "\n")
    added = append_ledger(os.path.join(REPO, "ledger.csv"), [dict(zip(
        ["lever", "test", "n", "effect", "uncertainty", "verdict"], r), run_date=run_date, data_through=L,
        prereg=PREREG, result=result) for r in rows])
    print(f"ledger.csv +{added} rows · {result}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
