import unittest

from audit.brief import render_brief


SAMPLE_ROWS = [
    {
        "run_date": "2026-11-26",
        "data_through": "2026-09",
        "lever": "fines",
        "test": "DiD own pre-trend removed, placebo year (fixed Apr-Sep window)",
        "n": "21",
        "effect": "+0.44% per 1 violation/1,000 units",
        "uncertainty": "p 0.1615 · May.. +0.62% p 0.0660",
        "verdict": "WEAK",
        "prereg": "prereg/2026-11-26-did-placebo.md",
        "result": "results/2026-11-26-did-placebo.txt",
    },
    {
        "run_date": "2026-12-03",
        "data_through": "2026-10",
        "lever": "fines",
        "test": "naive post vs year before",
        "n": "21",
        "effect": "-0.48% per 1 violation/1,000 units",
        "uncertainty": "p 0.0007",
        "verdict": "looks harmful",
        "prereg": "prereg/2026-12-03-monthly-ledger.md",
        "result": "results/2026-12-03-ledger-through-2026-10.txt",
    },
    {
        "run_date": "2026-12-03",
        "data_through": "2026-10",
        "lever": "fines",
        "test": "DiD own pre-trend removed, placebo year",
        "n": "21",
        "effect": "+0.51% per 1 violation/1,000 units",
        "uncertainty": "p 0.1041 · May.. +0.67% p 0.0465",
        "verdict": "WEAK",
        "prereg": "prereg/2026-12-03-monthly-ledger.md",
        "result": "results/2026-12-03-ledger-through-2026-10.txt",
    },
    {
        "run_date": "2026-12-03",
        "data_through": "2026-10",
        "lever": "school_collection",
        "test": "pickup start SY2025-26 vs same-borough controls",
        "n": "7",
        "effect": "-1.8% household compost tons (Oct-Jun)",
        "uncertainty": "p 0.7678 vs 40 controls",
        "verdict": "not detected",
        "prereg": "prereg/2026-12-03-monthly-ledger.md",
        "result": "results/2026-12-03-ledger-through-2026-10.txt",
    },
]


class TestBrief(unittest.TestCase):
    def test_renders_latest_month_and_core_numbers(self):
        html = render_brief(SAMPLE_ROWS)
        self.assertIn("2026-10", html)
        self.assertIn("-0.48%", html)
        self.assertIn("+0.51%", html)
        self.assertIn("p 0.104", html)
        self.assertIn("-1.8%", html)
        self.assertIn("p 0.77", html)
        self.assertIn("FY2028", html)
        self.assertIn("Decision rule", html)

    def test_latest_table_excludes_prior_month_rows(self):
        html = render_brief(SAMPLE_ROWS)
        latest_section = html.split("<!-- prior-runs -->")[0]
        self.assertNotIn("+0.44%", latest_section)
        self.assertIn("2026-09", html)

    def test_escapes_html_in_cells(self):
        rows = [dict(SAMPLE_ROWS[1], test="naive <script>alert(1)</script>")]
        html = render_brief(rows)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_empty_rows_raises(self):
        with self.assertRaises(ValueError):
            render_brief([])


if __name__ == "__main__":
    unittest.main()
