import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from statement_analyzer import categorize, monthly_chart_svg, parse_rows, summarize

ROWS = [
    {"date": "2026-10-01", "description": "Monthly Salary", "amount": "10000"},
    {"date": "2026-10-03", "description": "Apartment Rent", "amount": "-4000"},
    {"date": "2026-10-05", "description": "City Supermarket", "amount": "-500"},
    {"date": "2026-11-01", "description": "Monthly Salary", "amount": "10000"},
    {"date": "2026-11-06", "description": "City Supermarket", "amount": "-700"},
    {"date": "bad-date", "description": "Broken row", "amount": "-10"},
    {"date": "2026-11-07", "description": "", "amount": "-10"},
]


class TestStatementAnalyzer(unittest.TestCase):
    def setUp(self):
        self.transactions, self.skipped = parse_rows(ROWS)
        self.summary = summarize(self.transactions)

    def test_categorize_keywords(self):
        self.assertEqual(categorize("City Supermarket"), "Groceries")
        self.assertEqual(categorize("Monthly Salary"), "Income")
        self.assertEqual(categorize("Something Unknown"), "Other")

    def test_bad_rows_are_skipped_and_counted(self):
        self.assertEqual(self.skipped, 2)
        self.assertEqual(len(self.transactions), 5)

    def test_income_spending_net(self):
        self.assertEqual(self.summary["income"], 20000)
        self.assertEqual(self.summary["spending"], 5200)
        self.assertEqual(self.summary["net"], 14800)

    def test_savings_rate(self):
        self.assertEqual(self.summary["savings_rate_pct"], 74.0)

    def test_category_totals_sorted_desc(self):
        cats = list(self.summary["by_category"].items())
        self.assertEqual(cats[0], ("Housing", 4000))
        self.assertEqual(self.summary["by_category"]["Groceries"], 1200)

    def test_monthly_totals(self):
        self.assertEqual(self.summary["by_month"]["2026-10"]["spending"], 4500)
        self.assertEqual(self.summary["by_month"]["2026-11"]["net"], 9300)

    def test_largest_expense_first(self):
        self.assertEqual(self.summary["largest_expenses"][0]["amount"], -4000)

    def test_chart_svg_contains_months_and_bars(self):
        svg = monthly_chart_svg(self.summary["by_month"])
        self.assertIn("<svg", svg)
        self.assertIn("2026-10", svg)
        self.assertIn("#16a34a", svg)


if __name__ == "__main__":
    unittest.main()
