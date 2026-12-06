import os
import unittest

from audit.claims import (at_median, expected_claims, internal_traces, match_share, mde_pct, missing_claims,
                          violation_total)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROWS = [
    {"run_date": "2026-11-26", "data_through": "2026-09", "lever": "fines",
     "test": "DiD own pre-trend removed, placebo year (fixed Apr-Sep window)", "n": "21",
     "effect": "+0.44% per 1 violation/1,000 units", "uncertainty": "p 0.1615 · May.. +0.62% p 0.0660", "verdict": "WEAK"},
    {"run_date": "2026-12-03", "data_through": "2026-10", "lever": "fines", "test": "naive post vs year before", "n": "21",
     "effect": "-0.48% per 1 violation/1,000 units", "uncertainty": "p 0.0007", "verdict": "looks harmful"},
    {"run_date": "2026-12-03", "data_through": "2026-10", "lever": "fines",
     "test": "DiD own pre-trend removed, placebo year", "n": "21",
     "effect": "+0.51% per 1 violation/1,000 units", "uncertainty": "p 0.1041 · May.. +0.67% p 0.0465", "verdict": "WEAK"},
    {"run_date": "2026-12-03", "data_through": "2026-10", "lever": "fines", "test": "same-month two-way FE 2024-10..2026-10",
     "n": "59", "effect": "-0.0028 pp compost share per 1 violation/1,000 units",
     "uncertainty": "95% CI [-0.0268, +0.0237]", "verdict": "not detected"},
    {"run_date": "2026-12-03", "data_through": "2026-10", "lever": "school_collection",
     "test": "pickup start SY2025-26 vs same-borough controls", "n": "7",
     "effect": "-1.8% household compost tons (Oct-Jun)", "uncertainty": "p 0.7678 vs 40 controls", "verdict": "not detected"},
]


class ClaimTests(unittest.TestCase):
    def test_claims_come_from_latest_data_month_only(self):
        c = expected_claims(ROWS, violations=46683)
        self.assertEqual(c["data_through"], "2026-10")
        self.assertEqual(c["naive_effect"], "-0.48%")
        self.assertEqual(c["naive_p"], "p 0.0007")
        self.assertEqual(c["did_effect"], "+0.51%")
        self.assertEqual(c["did_p"], "p 0.104")
        self.assertEqual(c["did_may"], "+0.67% (p 0.047)")
        self.assertEqual(c["twfe_ci"], "[-0.027, +0.024]")
        self.assertEqual(c["school_effect"], "-1.8%")
        self.assertEqual(c["school_p"], "p 0.77")
        self.assertEqual(c["violations"], "46,683")
        self.assertEqual(c["mde"], "+0.9%")

    def test_mde_is_2_8_times_se_implied_by_two_sided_p(self):
        self.assertAlmostEqual(mde_pct(0.51, 0.1041), 0.879, places=2)
        self.assertAlmostEqual(mde_pct(0.44, 0.1615), 0.880, places=2)

    def test_violation_total_counts_window_inclusive(self):
        rows = [{"m": "2026-03-01T00:00:00.000", "n": "5"}, {"m": "2026-04-01T00:00:00.000", "n": "2"},
                {"m": "2026-10-01T00:00:00.000", "n": "3"}, {"m": "2026-11-01T00:00:00.000", "n": "7"}]
        self.assertEqual(violation_total(rows, "2026-04", "2026-10"), 5)

    def test_missing_claims_names_absent_numbers(self):
        c = {"did_effect": "+0.51%", "did_p": "p 0.104"}
        self.assertEqual(missing_claims("DiD +0.51% (p 0.104)", c), [])
        self.assertEqual(missing_claims("DiD +0.44% (p 0.16)", c), ["did_effect", "did_p"])

    def test_internal_traces_flags_vault_links_paths_and_korean(self):
        self.assertEqual(internal_traces("clean English text, see prereg/x.md"), [])
        self.assertEqual(len(internal_traces("see [[projects/x]] 메모")), 3)

    def test_at_median_turns_slope_into_percent_and_tons(self):
        x = {"a": 10.0, "b": 12.0, "c": 30.0}
        tons = {"a": 100.0, "b": 200.0, "c": 400.0}
        self.assertEqual(at_median(x, tons, 0.5), (12.0, 6.0, 12.0))

    def test_match_share_counts_violations_not_rows(self):
        rows = [{"b": "QUEENS", "blk": "1", "n": "999"}, {"b": "BRONX", "blk": "2", "n": "1"},
                {"b": "BRONX", "blk": "x", "n": "5"}]
        self.assertAlmostEqual(match_share(rows, {("QN", 1): "401"}, {"QUEENS": "QN", "BRONX": "BX"}), 99.4, places=1)

    def test_submission_and_readme_match_ledger_and_data(self):
        from audit.check_claims import check
        problems = check(REPO)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_check_leaves_no_file_open(self):
        import gc
        import warnings
        from audit.check_claims import check
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            check(REPO)
            gc.collect()
        self.assertEqual([w for w in caught if issubclass(w.category, ResourceWarning)], [])


if __name__ == "__main__":
    unittest.main()
