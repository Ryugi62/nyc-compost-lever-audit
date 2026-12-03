"""Pure estimation functions (no I/O). Ubiquitous language: district, intensity, outcome, placebo, DiD."""
import math
import random
from collections import defaultdict


def months(y1, m1, n):
    out, y, m = [], y1, m1
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def log_change(series, before, after):
    """ln(mean(after)) - ln(mean(before)); None if either mean is not positive."""
    a = sum(series.get(m, 0.0) for m in before) / len(before)
    b = sum(series.get(m, 0.0) for m in after) / len(after)
    return math.log(b / a) if a > 0 and b > 0 else None


def did_outcome(series, pre_before, pre_after, post_before, post_after):
    """(post change) - (pre-trend change)."""
    post = log_change(series, post_before, post_after)
    pre = log_change(series, pre_before, pre_after)
    return None if post is None or pre is None else post - pre


def center_within(groups, values):
    byg = defaultdict(list)
    for k, g in groups.items():
        byg[g].append(k)
    return {k: values[k] - sum(values[j] for j in byg[groups[k]]) / len(byg[groups[k]]) for k in groups}


def slope(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((a - mx) ** 2 for a in xs)
    if sxx == 0:
        raise ValueError("no variation in x")
    return sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sxx


def within_slope_perm(groups, x, y, n_perm=10000, seed=20261126):
    """Slope of within-group-centered y on x; two-sided permutation p shuffling x inside groups."""
    keys = sorted(groups)
    g = {k: groups[k] for k in keys}
    xc, yc = center_within(g, {k: x[k] for k in keys}), center_within(g, {k: y[k] for k in keys})
    b = slope([xc[k] for k in keys], [yc[k] for k in keys])
    rnd = random.Random(seed)
    byg = defaultdict(list)
    for k in keys:
        byg[g[k]].append(k)
    hits = 0
    for _ in range(n_perm):
        perm = {}
        for grp in sorted(byg):
            members = byg[grp]
            vals = [xc[k] for k in members]
            rnd.shuffle(vals)
            perm.update(zip(members, vals))
        if abs(slope([perm[k] for k in keys], [yc[k] for k in keys])) >= abs(b) - 1e-12:
            hits += 1
    return b, hits / n_perm


def verdict(beta_main, p_main, beta_no_april):
    """Pre-registered decision line (prereg/2026-11-26-did-placebo.md)."""
    if beta_main > 0 and p_main < 0.05 and beta_no_april > 0:
        return "PASS"
    if beta_main > 0:
        return "WEAK"
    return "NULL_OR_NEGATIVE"


# ---- monthly ledger (prereg/2026-12-03-monthly-ledger.md) ----

def latest_common_month(series_by_district):
    """Latest month present for every district."""
    common = None
    for s in series_by_district.values():
        common = set(s) if common is None else common & set(s)
    if not common:
        raise ValueError("no month common to all districts")
    return max(common)


def _ym(m):
    y, mm = m.split("-")
    return int(y), int(mm)


def rolling_windows(start, through, years_back=3):
    """{0: start..through, k: same months k years earlier}; at most 12 months."""
    (y0, m0), (y1, m1) = _ym(start), _ym(through)
    n = (y1 - y0) * 12 + (m1 - m0) + 1
    if n < 1 or n > 12:
        raise ValueError(f"post window must be 1..12 months, got {n} — register a new test")
    return {k: months(y0 - k, m0, n) for k in range(years_back + 1)}


def _demean2(units, months_, v):
    ri, mi = defaultdict(float), defaultdict(float)
    g = sum(v.values()) / len(v)
    for (u, m), val in v.items():
        ri[u] += val / len(months_)
        mi[m] += val / len(units)
    return {k: val - ri[k[0]] - mi[k[1]] + g for k, val in v.items()}


def twfe(units, months_, y, xs):
    """Two-way (unit + month) fixed-effects OLS on a balanced panel. y, xs[i]: {(unit, month): value}.
    Units may repeat (bootstrap); repeated units are treated as distinct clusters."""
    keys = [(i, m) for i in range(len(units)) for m in months_]
    idx = list(range(len(units)))
    Y = _demean2(idx, months_, {(i, m): y[(units[i], m)] for i, m in keys})
    X = [_demean2(idx, months_, {(i, m): x[(units[i], m)] for i, m in keys}) for x in xs]
    p = len(X)
    A = [[sum(X[a][k] * X[b][k] for k in keys) for b in range(p)] + [sum(X[a][k] * Y[k] for k in keys)]
         for a in range(p)]
    for i in range(p):
        piv = A[i][i]
        if abs(piv) < 1e-12:
            raise ValueError("singular design")
        A[i] = [v / piv for v in A[i]]
        for r in range(p):
            if r != i:
                f = A[r][i]
                A[r] = [a - f * b for a, b in zip(A[r], A[i])]
    return [A[i][p] for i in range(p)]


def twfe_bootstrap(units, months_, y, x, n_boot=300, seed=20261125):
    """(estimate, lo, hi): single regressor, district-cluster bootstrap, 2.5/97.5 percentiles."""
    est = twfe(units, months_, y, [x])[0]
    rnd = random.Random(seed)
    bs = []
    for _ in range(n_boot):
        try:
            bs.append(twfe([rnd.choice(units) for _ in units], months_, y, [x])[0])
        except ValueError:
            continue
    bs.sort()
    lo, hi = bs[int(0.025 * len(bs))], bs[min(len(bs) - 1, int(0.975 * len(bs)))]
    return est, lo, hi


def interval_verdict(lo, hi):
    if lo > 0:
        return "detected +"
    if hi < 0:
        return "detected -"
    return "not detected"


def school_groups(sc, sy1, sy2, min_on=6):
    """ON = no pickup in year 1, >= min_on months in year 2; OFF the reverse; STAY-ON / STAY-OFF; else PART."""
    out = {}
    for d, s in sc.items():
        a = sum(1 for m in sy1 if s.get(m, 0) > 0)
        b = sum(1 for m in sy2 if s.get(m, 0) > 0)
        if a == 0 and b >= min_on:
            out[d] = "ON"
        elif a >= min_on and b == 0:
            out[d] = "OFF"
        elif a >= min_on and b >= min_on:
            out[d] = "STAY-ON"
        elif a == 0 and b == 0:
            out[d] = "STAY-OFF"
        else:
            out[d] = "PART"
    return out


def school_effect(chg, boro, treated):
    """Treated-count-weighted mean over boroughs of (mean treated change - mean control change)."""
    num = w = 0
    for bo in sorted(set(boro[d] for d in chg)):
        t = [chg[d] for d in chg if boro[d] == bo and d in treated]
        c = [chg[d] for d in chg if boro[d] == bo and d not in treated]
        if t and c:
            num += len(t) * (sum(t) / len(t) - sum(c) / len(c))
            w += len(t)
    return num / w if w else None


def school_perm(chg, boro, treated, n_perm=10000, seed=20261126):
    """(effect, two-sided p) re-drawing the same number of treated districts inside each borough."""
    e = school_effect(chg, boro, treated)
    rnd = random.Random(seed)
    byb = defaultdict(list)
    for d in sorted(chg):
        byb[boro[d]].append(d)
    nt = defaultdict(int)
    for d in treated:
        nt[boro[d]] += 1
    hits = 0
    for _ in range(n_perm):
        tt = set()
        for bo in sorted(byb):
            if nt[bo]:
                tt.update(rnd.sample(byb[bo], nt[bo]))
        if abs(school_effect(chg, boro, tt)) >= abs(e) - 1e-12:
            hits += 1
    return e, hits / n_perm
