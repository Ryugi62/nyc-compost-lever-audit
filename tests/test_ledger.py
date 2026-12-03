import datetime as dt
import gzip
import json
import os
import subprocess
import tempfile
import unittest

from audit.core import (interval_verdict, latest_common_month, rolling_windows, school_effect, school_groups,
                        twfe, twfe_bootstrap)
from audit.prereg import order_problems, push_times_from_activity, push_times_from_events
from audit import ledger as L

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class WindowTests(unittest.TestCase):
    def test_latest_common_month_ignores_partial_newest_month(self):
        s = {"401": {"2026-09": 1, "2026-10": 1}, "402": {"2026-09": 1}}
        self.assertEqual(latest_common_month(s), "2026-09")
        s["402"]["2026-10"] = 2
        self.assertEqual(latest_common_month(s), "2026-10")

    def test_rolling_windows_shift_whole_years(self):
        w = rolling_windows("2026-04", "2026-10")
        self.assertEqual(w[0], ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"])
        self.assertEqual(w[3][0], "2023-04")
        self.assertEqual(len(w[1]), 7)

    def test_rolling_windows_refuse_more_than_12_months(self):
        with self.assertRaises(ValueError):
            rolling_windows("2026-04", "2027-04")
        with self.assertRaises(ValueError):
            rolling_windows("2026-04", "2026-03")


class TwfeTests(unittest.TestCase):
    def _panel(self, beta):
        units, months = [f"d{i}" for i in range(12)], [f"m{j}" for j in range(10)]
        x = {(u, m): float((i * 7 + j * 3) % 5) for i, u in enumerate(units) for j, m in enumerate(months)}
        y = {(u, m): beta * x[(u, m)] + 2.0 * i - 0.5 * j for i, u in enumerate(units) for j, m in enumerate(months)}
        return units, months, x, y

    def test_twfe_recovers_planted_effect_despite_unit_and_month_effects(self):
        units, months, x, y = self._panel(0.3)
        self.assertAlmostEqual(twfe(units, months, y, [x])[0], 0.3, places=9)

    def test_twfe_bootstrap_is_seeded_and_brackets_truth(self):
        units, months, x, y = self._panel(-0.2)
        a = twfe_bootstrap(units, months, y, x, n_boot=50, seed=1)
        b = twfe_bootstrap(units, months, y, x, n_boot=50, seed=1)
        self.assertEqual(a, b)
        est, lo, hi = a
        self.assertTrue(lo <= -0.2 <= hi)
        self.assertEqual(interval_verdict(lo, hi), "detected -")

    def test_interval_verdict(self):
        self.assertEqual(interval_verdict(-0.03, 0.02), "not detected")
        self.assertEqual(interval_verdict(0.01, 0.02), "detected +")


class SchoolTests(unittest.TestCase):
    def test_groups_by_months_with_pickup(self):
        sy1, sy2 = ["a1", "a2", "a3"], ["b1", "b2", "b3"]
        sc = {"x": {"b1": 1, "b2": 1, "b3": 1}, "y": {"a1": 1, "a2": 1, "a3": 1, "b1": 1, "b2": 1, "b3": 1}, "z": {}}
        g = school_groups(sc, sy1, sy2, min_on=3)
        self.assertEqual(g, {"x": "ON", "y": "STAY-ON", "z": "STAY-OFF"})

    def test_school_effect_is_within_borough(self):
        chg = {"t1": 0.30, "c1": 0.10, "t2": 0.05, "c2": -0.15}
        boro = {"t1": "A", "c1": "A", "t2": "B", "c2": "B"}
        self.assertAlmostEqual(school_effect(chg, boro, {"t1", "t2"}), 0.20, places=12)


class PreregTests(unittest.TestCase):
    def test_order_problems_flags_result_before_prereg(self):
        t = {"prereg/a.md": dt.datetime(2026, 11, 26, 1, 0), "results/a.txt": dt.datetime(2026, 11, 26, 1, 1),
             "prereg/b.md": dt.datetime(2026, 11, 26, 2, 0), "results/b.txt": dt.datetime(2026, 11, 26, 1, 0)}
        rows = [("prereg/a.md", "results/a.txt"), ("prereg/b.md", "results/b.txt"), ("prereg/c.md", "results/a.txt")]
        probs = order_problems(rows, t)
        self.assertEqual(len(probs), 2)
        self.assertIn("results/b.txt", probs[0])
        self.assertIn("missing", probs[1])

    def test_push_times_from_public_events(self):
        ev = [{"type": "PushEvent", "created_at": "2026-11-25T22:02:30Z",
               "payload": {"head": "42a58d6abc", "commits": [{"sha": "42a58d6abc"}]}},
              {"type": "WatchEvent", "created_at": "2026-11-26T00:00:00Z", "payload": {}}]
        self.assertEqual(push_times_from_events(ev), {"42a58d6abc": dt.datetime(2026, 11, 25, 22, 2, 30)})

    def test_push_times_from_activity_include_branch_creation(self):
        # The public events API omits the first push (CreateEvent) and lags hours; the activity API lists every push.
        act = [{"timestamp": "2026-11-25T22:28:46Z", "activity_type": "push", "before": "42a58d6", "after": "4e5be82"},
               {"timestamp": "2026-11-25T22:02:44Z", "activity_type": "branch_creation", "before": "0" * 40,
                "after": "42a58d6"},
               {"timestamp": "2026-11-26T00:00:00Z", "activity_type": "force_push", "before": "4e5be82",
                "after": "deadbee"}]
        self.assertEqual(push_times_from_activity(act), {"42a58d6": dt.datetime(2026, 11, 25, 22, 2, 44),
                                                         "4e5be82": dt.datetime(2026, 11, 25, 22, 28, 46)})

    def test_this_repo_registered_before_first_result(self):
        if not os.path.isdir(os.path.join(REPO, ".git")):
            self.skipTest("not a git checkout")
        from audit.check_prereg import git_first_commit_times
        t = git_first_commit_times(REPO, ["prereg/2026-11-26-did-placebo.md", "results/2026-11-26-did-placebo.txt"])
        self.assertEqual(order_problems([("prereg/2026-11-26-did-placebo.md",
                                          "results/2026-11-26-did-placebo.txt")], t), [])


class LedgerTests(unittest.TestCase):
    def test_append_is_idempotent_per_data_through(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ledger.csv")
            row = {"run_date": "2026-12-03", "data_through": "2026-10", "lever": "fines", "test": "did",
                   "n": 21, "effect": "+0.1%", "uncertainty": "p 0.2", "verdict": "WEAK", "prereg": "prereg/x.md"}
            self.assertEqual(L.append_ledger(p, [row]), 1)
            self.assertEqual(L.append_ledger(p, [dict(row, run_date="2026-12-04")]), 0)
            with open(p) as f:
                self.assertEqual(len(f.read().strip().splitlines()), 2)

    def test_loader_maps_blocks_to_majority_district(self):
        with tempfile.TemporaryDirectory() as d:
            with open(f"{d}/dsny.json", "w") as f:
                json.dump([{"month": "2026 / 04", "borough": "Queens", "communitydistrict": "01", "borough_id": "4",
                            "refusetonscollected": "90", "resorganicstons": "10"}], f)
            with gzip.open(f"{d}/pluto.json.gz", "wt") as f:
                json.dump([{"borough": "QN", "block": "5", "cd": "401", "n": "9", "u": "100"},
                           {"borough": "QN", "block": "5", "cd": "402", "n": "1", "u": "900"}], f)
            with open(f"{d}/oath.json", "w") as f:
                json.dump([{"b": "QUEENS", "blk": "00005", "m": "2026-04-01T00:00:00.000", "n": "3"}], f)
            inp = L.load_inputs(d, names={"dsny": "dsny.json", "pluto": "pluto.json.gz", "oath": "oath.json"})
            self.assertEqual(inp.vio[("401", "2026-04")], 3)
            self.assertEqual(inp.units["402"], 900.0)
            self.assertAlmostEqual(inp.org["401"]["2026-04"], 10.0)
            self.assertAlmostEqual(inp.tot["401"]["2026-04"], 100.0)


class FetchTests(unittest.TestCase):
    def test_oath_is_split_into_month_bounds_through_current_month(self):
        from audit.fetch import month_starts, oath_params
        b = month_starts("2026-10", dt.date(2026, 12, 3))
        self.assertEqual(b, ["2026-10-01", "2026-11-01", "2026-12-01", "2027-01-01"])
        self.assertIn("violation_date < '2026-11-01'", oath_params(b[0], b[1])["$where"])


class RegressionTests(unittest.TestCase):
    def test_frozen_2026_11_26_inputs_reproduce_registered_numbers(self):
        names = {"dsny": "dsny-2023-2026.json", "oath": "oath-organic-blk-month-2024-10_2026-11.json",
                 "pluto": "pluto-blk-cd.json.gz"}
        d = os.path.join(REPO, "data")
        if not os.path.exists(os.path.join(d, names["dsny"])):
            self.skipTest("frozen inputs not present")
        through, rows, _ = L.compute(L.load_inputs(d, names), through="2026-09")
        self.assertEqual(through, "2026-09")
        self.assertEqual(rows[0][3].split()[0], "-0.60%")   # naive, results/2026-11-26-did-placebo.txt
        self.assertEqual(rows[1][3].split()[0], "+0.44%")   # registered DiD
        self.assertTrue(rows[1][4].startswith("p 0.1615"))
        self.assertIn("+0.62% p 0.0660", rows[1][4])
        self.assertEqual(rows[1][5], "WEAK")
        self.assertEqual(rows[3][3].split()[0], "-1.8%")    # school collection


if __name__ == "__main__":
    unittest.main()
