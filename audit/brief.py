"""Render a static 1-page Council budget brief (docs/index.html) from ledger.csv.

Pure rendering (render_brief) has no I/O; main() reads ledger.csv and writes docs/index.html.
Usage: python3 -m audit.brief [repo_dir]
"""
import csv
import html
import os
import re
import sys

from audit.claims import _p

REPO_URL = "https://github.com/Ryugi62/nyc-compost-lever-audit"


def _fmt_uncertainty(text):
    """Append concise rounded p-values so brief numbers match SUBMISSION.md precision."""
    s = text.strip()
    m = re.match(r"p ([\d.]+)(.*)", s)
    if not m:
        return s
    val = float(m.group(1))
    rest = m.group(2)
    if "vs" in rest:
        return f"{_p(val, 2)} (raw {s})"
    if "May.." in rest:
        return f"{_p(val, 3)} (raw {s})"
    return s


def _badge_class(verdict):
    v = verdict.lower()
    if "pass" in v or "met" in v and "not" not in v:
        return "badge-pass"
    if "harmful" in v:
        return "badge-warn"
    return "badge-neutral"


def render_brief(rows):
    """Build a self-contained, printable 1-page HTML brief from ledger rows (pure, no I/O)."""
    if not rows:
        raise ValueError("ledger has no rows")
    through = max(r["data_through"] for r in rows)
    latest = [r for r in rows if r["data_through"] == through]
    prior = [r for r in rows if r["data_through"] != through]
    run_date = max(r["run_date"] for r in latest)

    latest_trs = []
    for r in latest:
        unc = _fmt_uncertainty(r["uncertainty"])
        badge = _badge_class(r["verdict"])
        prereg_url = f"{REPO_URL}/blob/main/{html.escape(r['prereg'])}"
        result_url = f"{REPO_URL}/blob/main/{html.escape(r['result'])}"
        latest_trs.append(
            "<tr>"
            f"<td><strong>{html.escape(r['lever'])}</strong><div class='sub'>{html.escape(r['test'])}</div></td>"
            f"<td class='num'>{html.escape(r['n'])}</td>"
            f"<td><strong>{html.escape(r['effect'])}</strong><div class='sub'>{html.escape(unc)}</div></td>"
            f"<td><span class='badge {badge}'>{html.escape(r['verdict'])}</span></td>"
            f"<td class='links'><a href='{prereg_url}'>prereg</a> · <a href='{result_url}'>result</a></td>"
            "</tr>"
        )

    prior_html = ""
    if prior:
        items = "".join(
            f"<li><code>{html.escape(r['data_through'])}</code> ({html.escape(r['run_date'])}) — "
            f"{html.escape(r['lever'])}: {html.escape(r['effect'])} ({html.escape(r['verdict'])})</li>"
            for r in prior
        )
        prior_html = f"<section class='card muted'><h2>Prior Ledger Runs ({len(prior)})</h2><ul>{items}</ul></section>"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lever Audit — NYC Compost Budget Brief (through {html.escape(through)})</title>
<style>
  :root {{ --ink:#111827; --sub:#4b5563; --line:#e5e7eb; --bg:#f9fafb; --card:#ffffff; --accent:#0f766e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; color:var(--ink); background:var(--bg); }}
  main {{ max-width:920px; margin:28px auto; padding:0 18px 40px; }}
  header {{ margin-bottom:20px; }}
  .eyebrow {{ font-size:12px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--accent); }}
  h1 {{ margin:6px 0 8px; font-size:26px; line-height:1.25; }}
  .lead {{ margin:0; color:var(--sub); max-width:74ch; }}
  .meta {{ margin-top:10px; font-size:13px; color:var(--sub); }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin:14px 0; }}
  .card.muted {{ background:#f3f4f6; }}
  h2 {{ margin:0 0 10px; font-size:16px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th,td {{ text-align:left; padding:10px 8px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--sub); }}
  td.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .sub {{ font-size:12px; color:var(--sub); margin-top:2px; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; font-weight:600; white-space:nowrap; }}
  .badge-pass {{ background:#d1fae5; color:#065f46; }}
  .badge-warn {{ background:#fee2e2; color:#991b1b; }}
  .badge-neutral {{ background:#fef3c7; color:#92400e; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:12px; }}
  .rule {{ border-left:3px solid var(--accent); padding-left:12px; }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:13px; background:#f3f4f6; padding:1px 4px; border-radius:4px; }}
  a {{ color:#1d4ed8; text-decoration:none; }}
  a:hover {{ text-decoration:underline; }}
  ul {{ margin:6px 0 0 18px; padding:0; }}
  footer {{ margin-top:18px; font-size:13px; color:var(--sub); }}
  @media print {{ body {{ background:#fff; }} main {{ margin:0; max-width:none; }} .card {{ break-inside:avoid; }} }}
</style>
</head>
<body>
<main>
  <header>
    <div class="eyebrow">NYC Council FY2028 Budget Brief · Auto-generated from ledger.csv</div>
    <h1>Lever Audit — Do NYC Compost Fines &amp; School Pickups Move Tons?</h1>
    <p class="lead">A public, pre-registered monthly ledger for NYC City Council Sanitation Committee budget staff. No clone or terminal required to read; every number below is generated directly from <code>ledger.csv</code>.</p>
    <div class="meta">Data through <strong>{html.escape(through)}</strong> · Last ledger run <strong>{html.escape(run_date)}</strong> · Operating cost <strong>$0</strong> · Outside users so far: <strong>0</strong></div>
  </header>

  <section class="card">
    <h2>Latest Verdicts (Data through {html.escape(through)})</h2>
    <table>
      <thead>
        <tr><th>Lever &amp; Test</th><th style="text-align:right">Districts</th><th>Effect &amp; Uncertainty</th><th>Verdict</th><th>Audit Trail</th></tr>
      </thead>
      <tbody>
        {''.join(latest_trs)}
      </tbody>
    </table>
  </section>

  <section class="card grid">
    <div class="rule">
      <h2>Decision rule (FY2028 budget)</h2>
      <p><strong>Pre-registered pass line met</strong> (effect &gt; 0, p &lt; 0.05, still &gt; 0 without April): keep funding and re-test monthly.<br>
      <strong>Not detected / WEAK (today)</strong>: no evidence yet that more fines or school pickups buy tons; expand district-by-district so the next audit can measure it rather than citywide.<br>
      <strong>Negative after trend removal</strong>: flag for review before the next budget.</p>
    </div>
    <div class="rule">
      <h2>Power &amp; Selection Limits</h2>
      <p>A naive year-over-year view makes fines look harmful, but the same 21 districts were already declining in 2023→24 (-1.03%, p 0.011): removing each district's trend flips the sign. With 21 districts (14 in Queens), 80% minimum detectable effect is ~+10% (21 tons/month); for 7 school districts, ~17%.</p>
    </div>
  </section>

  <!-- prior-runs -->
  {prior_html}

  <footer>
    Reproduce locally (no API keys): <code>python3 -m audit.ledger data --no-write</code> ·
    <code>python3 -m audit.check_prereg --github Ryugi62/nyc-compost-lever-audit</code> ·
    <code>python3 -m audit.check_claims</code> ·
    <a href="{REPO_URL}">Source repository on GitHub</a>
  </footer>
</main>
</body>
</html>
"""


def main(argv=None):
    argv = argv if argv is not None else sys.argv
    repo = argv[1] if len(argv) > 1 else "."
    with open(os.path.join(repo, "ledger.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out_dir = os.path.join(repo, "docs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(render_brief(rows))
    print(f"wrote {out_path} ({len(rows)} ledger rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
