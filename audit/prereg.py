"""Pre-registration order rules (pure). A result counts only if its pre-registration was published first."""
import datetime as dt


def order_problems(rows, first_time):
    """rows: [(prereg_path, result_path)]; first_time: path -> datetime of first commit/push. Returns messages."""
    out = []
    for pre, res in rows:
        if pre not in first_time or res not in first_time:
            out.append(f"missing timestamp: {pre if pre not in first_time else res}")
        elif not first_time[pre] < first_time[res]:
            out.append(f"{res} published {first_time[res]} not after its pre-registration {pre} {first_time[pre]}")
    return out


def push_times_from_events(events):
    """GitHub public events -> {commit sha: server push time (UTC, naive)} for every pushed commit."""
    out = {}
    for e in events:
        if e.get("type") != "PushEvent":
            continue
        t = dt.datetime.strptime(e["created_at"], "%Y-%m-%dT%H:%M:%SZ")
        p = e.get("payload", {})
        shas = [c["sha"] for c in p.get("commits", [])] or ([p["head"]] if p.get("head") else [])
        for s in shas:
            out[s] = min(out.get(s, t), t)
    return out


def push_times_from_activity(activity):
    """GitHub repo activity API -> {head sha after push: server push time (UTC, naive)}.
    Counts ordinary pushes and branch creation; force pushes are ignored (they can rewrite history)."""
    out = {}
    for a in activity:
        if a.get("activity_type") not in ("push", "branch_creation"):
            continue
        t = dt.datetime.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
        out[a["after"]] = min(out.get(a["after"], t), t)
    return out
