"""Numbers quoted in the write-ups, derived from the ledger and the inputs (pure, no I/O).

Every number a reader sees in SUBMISSION.md / README.md must equal one of these strings, so a new data month
that changes the ledger makes the documents fail the check until they are updated.
"""
import math
import re
from decimal import ROUND_HALF_UP, Decimal


def _num(s):
    return float(re.match(r"[+-]?\d+(?:\.\d+)?", s.strip().replace("−", "-")).group(0))


def _signed(x, nd):
    return f"{x:+.{nd}f}"


def _p(x, nd):
    # half-up on the printed decimal (0.0465 -> 0.047), not binary-float rounding
    return "p " + str(Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def _inv_norm(q):
    # Acklam-free bisection on erf: precise enough for 2-3 significant digits.
    lo, hi = 0.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def mde_pct(beta, p_two_sided):
    """Minimum detectable effect at 80% power, alpha 0.05: 2.8 x SE, SE implied by beta and its two-sided p."""
    se = abs(beta) / _inv_norm(1 - p_two_sided / 2)
    return 2.8 * se


def violation_total(rows, first, last):
    return sum(int(r["n"]) for r in rows if first <= r["m"][:7] <= last)


def at_median(intensity, tons, beta_pct):
    """Median-district reading of a log slope: (median intensity, % effect there, tons/month there)."""
    mx = _median(list(intensity.values()))
    eff = beta_pct * mx
    return mx, eff, eff * _median(list(tons.values())) / 100


def _median(v):
    v = sorted(v)
    h = len(v) // 2
    return v[h] if len(v) % 2 else (v[h - 1] + v[h]) / 2


def match_share(rows, cd_of_block, boro_abbr):
    """Percent of violations (weighted by count) whose tax block maps to a community district."""
    total = hit = 0
    for r in rows:
        n = int(r["n"])
        total += n
        try:
            key = (boro_abbr.get(r.get("b", "")), int(r.get("blk") or -1))
        except ValueError:
            continue
        hit += n if key in cd_of_block else 0
    return 100 * hit / total


def _row(rows, through, lever, test_prefix):
    hits = [r for r in rows if r["data_through"] == through and r["lever"] == lever and r["test"].startswith(test_prefix)]
    if len(hits) != 1:
        raise ValueError(f"expected 1 ledger row for {lever}/{test_prefix}/{through}, got {len(hits)}")
    return hits[0]


def expected_claims(rows, violations):
    through = max(r["data_through"] for r in rows)
    naive = _row(rows, through, "fines", "naive")
    did = _row(rows, through, "fines", "DiD")
    fe = _row(rows, through, "fines", "same-month two-way FE")
    school = _row(rows, through, "school_collection", "pickup start")

    did_b = _num(did["effect"])
    m = re.match(r"p ([\d.]+) · May\.\. ([+-][\d.]+)% p ([\d.]+)", did["uncertainty"])
    did_p, may_b, may_p = float(m.group(1)), float(m.group(2)), float(m.group(3))
    lo, hi = (float(x) for x in re.findall(r"[+-]?\d+\.\d+", fe["uncertainty"].split("[", 1)[1]))
    school_p = float(re.match(r"p ([\d.]+)", school["uncertainty"]).group(1))
    return {
        "data_through": through,
        "naive_effect": _signed(_num(naive["effect"]), 2) + "%",
        "naive_p": _p(float(naive["uncertainty"].split()[1]), 4),
        "did_effect": _signed(did_b, 2) + "%",
        "did_p": _p(did_p, 3),
        "did_may": f"{_signed(may_b, 2)}% ({_p(may_p, 3)})",
        "did_n": f"{did['n']} districts",
        "twfe_ci": f"[{_signed(lo, 3)}, {_signed(hi, 3)}]",
        "twfe_n": f"{fe['n']} districts",
        "school_effect": _signed(_num(school["effect"]), 1) + "%",
        "school_p": _p(school_p, 2),
        "violations": f"{violations:,}",
        "mde": f"+{mde_pct(did_b, did_p):.1f}%",
    }


def missing_claims(text, claims):
    return [k for k, v in claims.items() if v not in text]


_TRACES = [("vault link", re.compile(r"\[\[")), ("vault path", re.compile(r"\bprojects/")),
           ("non-English text", re.compile(r"[가-힣]+"))]


def internal_traces(text):
    return [f"{name}: {m.group(0)!r}" for name, rx in _TRACES for m in rx.finditer(text)]
