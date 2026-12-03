"""Download the three NYC Open Data inputs (no API key). Usage: python3 -m audit.fetch [data_dir]
Writes dsny-monthly.json, oath-organics-blk-month.json, pluto-blk-cd.json.gz and appends fetch-log.txt.
OATH is pulled one month at a time (one large grouped query times out on the public endpoint, 2026-12-03)."""
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://data.cityofnewyork.us/resource/"
OATH_START = "2024-10"
DSNY = ("ebb7-mvp5", {"$where": "month >= '2023 / 01'", "$limit": "50000"})
PLUTO = ("64uk-42ks", {"$select": "borough, block, cd, count(*) as n, sum(unitsres) as u",
                       "$group": "borough, block, cd", "$limit": "200000"})


def url(dataset, params):
    return BASE + dataset + ".json?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def month_starts(first, today):
    """['YYYY-MM-01', ...] from `first` through today's month, plus the next month as the end bound."""
    y, m = map(int, first.split("-"))
    end = (today.year + (today.month == 12), today.month % 12 + 1)
    out = []
    while (y, m) <= end:
        out.append(f"{y}-{m:02d}-01")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def oath_params(start, end):
    return {"$select": "violation_location_borough as b, violation_location_block_no as blk, "
                       "date_trunc_ym(violation_date) as m, count(*) as n",
            "$where": "issuing_agency like '%SANITATION%' AND charge_1_code_description like '%ORGANIC%' "
                      f"AND violation_date >= '{start}' AND violation_date < '{end}'",
            "$group": "b, blk, m", "$limit": "100000"}


def get(u, tries=3, timeout=240):
    for i in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=timeout) as r:
                return json.load(r)
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def main(d="data"):
    os.makedirs(d, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    log = []

    def save(name, rows, src):
        with (gzip.open if name.endswith(".gz") else open)(os.path.join(d, name), "wt") as f:
            json.dump(rows, f)
        log.append(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\t{len(rows)} rows\t{name}\t{src}")
        print(log[-1], flush=True)

    save("dsny-monthly.json", get(url(*DSNY)), url(*DSNY))
    bounds, oath = month_starts(OATH_START, now.date()), []
    for a, b in zip(bounds, bounds[1:]):
        oath += get(url("jz4z-kudi", oath_params(a, b)))
        print(f"  oath {a[:7]}: {len(oath)} rows so far", flush=True)
    save("oath-organics-blk-month.json", oath, url("jz4z-kudi", oath_params(bounds[0], bounds[-1])) + " (by month)")
    save("pluto-blk-cd.json.gz", get(url(*PLUTO)), url(*PLUTO))
    with open(os.path.join(d, "fetch-log.txt"), "a") as f:
        f.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
