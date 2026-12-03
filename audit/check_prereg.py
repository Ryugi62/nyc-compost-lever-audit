"""Check that every ledger row's pre-registration was published before its result.
Usage: python3 -m audit.check_prereg [--github owner/repo]
Default uses git commit times; --github uses GitHub server-side push times (repo activity API, no key).
The public events API is not used: it omits the branch-creation push and can lag by hours."""
import csv
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

from audit.prereg import order_problems, push_times_from_activity

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()


def first_commit(repo, path):
    out = _git(repo, "log", "--diff-filter=A", "--format=%H %cI", "--", path).splitlines()
    return out[-1].split() if out else None


def git_first_commit_times(repo, paths):
    t = {}
    for p in paths:
        fc = first_commit(repo, p)
        if fc:
            t[p] = dt.datetime.fromisoformat(fc[1]).astimezone(dt.timezone.utc).replace(tzinfo=None)
    return t


def github_push_times(repo, slug, paths):
    url = f"https://api.github.com/repos/{slug}/activity?per_page=100"
    activity = json.load(urllib.request.urlopen(url, timeout=30))
    pushes = sorted((t, s) for s, t in push_times_from_activity(activity).items())
    t = {}
    for p in paths:
        fc = first_commit(repo, p)
        if not fc:
            continue
        for when, head in pushes:  # earliest push whose head contains the commit
            ok = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", fc[0], head],
                                capture_output=True).returncode == 0
            if ok:
                t[p] = when
                break
    return t


def ledger_pairs(repo):
    path = os.path.join(repo, "ledger.csv")
    with open(path) as f:
        return sorted({(r["prereg"], r["result"]) for r in csv.DictReader(f)})


def main(argv):
    pairs = ledger_pairs(REPO)
    paths = sorted({p for pair in pairs for p in pair})
    if "--github" in argv:
        t, src = github_push_times(REPO, argv[argv.index("--github") + 1], paths), "GitHub push time (UTC)"
    else:
        t, src = git_first_commit_times(REPO, paths), "git commit time (UTC)"
    for pre, res in pairs:
        print(f"{pre} {t.get(pre)}  <  {res} {t.get(res)}   [{src}]")
    probs = order_problems(pairs, t)
    for p in probs:
        print("FAIL", p)
    print("OK" if not probs else f"{len(probs)} problem(s)")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
