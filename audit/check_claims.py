"""Check that every number in the write-ups equals the ledger / input data, and that no internal notes leaked.

Usage: python3 -m audit.check_claims [repo_dir]   (exit 0 = consistent)
"""
import csv
import json
import os
import sys

from audit.claims import (at_median, expected_claims, internal_traces, match_share, missing_claims, mde_pct,
                          violation_total)
from audit.core import rolling_windows
from audit.ledger import BM, _open, fines_sample, load_inputs

DOCS = {
    "SUBMISSION.md": None,
    "README.md": ["data_through", "did_effect", "did_p", "violations"],
    "docs/index.html": ["data_through", "naive_effect", "did_effect", "did_p", "school_effect", "school_p"],
}
OATH = "data/oath-organics-blk-month.json"


def _scale_claims(repo, rows, through, oath):
    """Numbers that put the DiD slope in tons and describe the data (all recomputed from bundled inputs)."""
    data = os.path.join(repo, "data")
    inp = load_inputs(data)
    post = rolling_windows("2026-04", through)[0]
    sample, x = fines_sample(inp, through, post)
    tons = {c: sum(inp.org[c][m] for m in post) / len(post) for c in sample}
    school = next(r for r in rows if r["data_through"] == through and r["lever"] == "school_collection")
    s_mde = mde_pct(float(school["effect"].split("%")[0]), float(school["uncertainty"].split()[1]))
    did = next(r for r in rows if r["data_through"] == through and r["test"].startswith("DiD"))
    beta = float(did["effect"].split("%")[0])
    p = float(did["uncertainty"].split()[1])
    mx, eff, t = at_median(x, tons, beta)
    _, mde_eff, mde_t = at_median(x, tons, mde_pct(beta, p))
    blocks = {}
    for r in _open(data, "pluto", None):
        try:
            k, cd = (r["borough"], int(r["block"])), r["cd"]
        except (KeyError, ValueError, TypeError):
            continue
        blocks[k] = cd
    prev = f"{int(post[0][:4]) - 1}"
    return {"median_intensity": f"{mx:.1f} violations per 1,000", "median_effect": f"+{eff:.0f}%",
            "median_tons": f"{t:.0f} tons", "mde_median": f"+{mde_eff:.0f}% ({mde_t:.0f} tons",
            "match": f"{match_share(oath, blocks, BM):.1f}%",
            "violations_prev": f"{violation_total(oath, prev + post[0][4:], prev + post[-1][4:]):,}",
            "months": f"{len(post)} months", "school_mde": f"about {s_mde:.0f}%"}


def check(repo):
    with open(os.path.join(repo, "ledger.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    through = max(r["data_through"] for r in rows)
    with open(os.path.join(repo, OATH), encoding="utf-8") as f:
        oath = json.load(f)
    claims = expected_claims(rows, violation_total(oath, "2026-04", through))
    claims.update(_scale_claims(repo, rows, through, oath))
    tests_dir = os.path.join(repo, "tests")
    n_tests = 0
    for name in os.listdir(tests_dir):
        if name.startswith("test_") and name.endswith(".py"):
            with open(os.path.join(tests_dir, name), encoding="utf-8") as f:
                n_tests += f.read().count("    def test_")
    claims["n_tests"] = f"{n_tests} tests"
    problems = []
    for name, keys in DOCS.items():
        with open(os.path.join(repo, name), encoding="utf-8") as f:
            text = f.read()
        want = claims if keys is None else {k: claims[k] for k in keys}
        problems += [f"{name}: missing {k} = {want[k]!r}" for k in missing_claims(text, want)]
        problems += [f"{name}: {t}" for t in internal_traces(text)]
    return problems


def main(argv):
    repo = argv[1] if len(argv) > 1 else "."
    problems = check(repo)
    for p in problems:
        print("FAIL", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
