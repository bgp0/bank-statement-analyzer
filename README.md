# 🏦 Bank Statement Analyzer

A zero-dependency Python CLI that turns a bank statement CSV into a clear spending summary: income vs spending, savings rate, category breakdown, monthly totals, largest expenses — and an optional SVG chart. Sample data included.

![Monthly income vs spending chart](assets/monthly-chart.svg)

## Features

- Reads `date,description,amount` CSV (positive = money in, negative = money out), from a file or stdin
- **Automatic categorization** by keyword rules: Income, Housing, Groceries, Dining, Transport, Utilities, Health, Entertainment, Shopping, Other
- Reports income, spending, net, **savings rate**, per-category totals with share %, per-month in/out/net, and the 5 largest expenses
- `--json` for machine-readable output, `--chart PATH` to write a monthly income-vs-spending SVG bar chart
- Malformed rows are skipped and counted in the report instead of crashing the run

## Tech & design decisions

- Python 3 standard library only (`csv`, `argparse`, `json`, `collections`) — nothing to install
- `parse_rows()` and `summarize()` are pure functions over plain dicts, so the whole pipeline is unit-testable without files
- Categorization rules are an ordered keyword table (first match wins) — easy to extend for your own bank's description formats
- The chart is hand-generated SVG: no plotting library, renders anywhere, diff-friendly in git

## Project structure

```
bank-statement-analyzer/
├── statement_analyzer.py            # CLI + parser + summary + SVG chart
├── samples/sample_statement.csv     # fictional 55-row statement (Oct–Dec 2026)
├── assets/monthly-chart.svg         # chart generated from the sample
├── tests/test_statement_analyzer.py # unittest suite (8 tests)
└── LICENSE
```

## Getting started

Requires Python 3.8+. No dependencies.

```bash
python3 statement_analyzer.py samples/sample_statement.csv
python3 statement_analyzer.py samples/sample_statement.csv --chart assets/monthly-chart.svg
python3 statement_analyzer.py --help
```

## Usage example

Real output on the included fictional sample:

```
$ python3 statement_analyzer.py samples/sample_statement.csv
Transactions : 55  (skipped rows: 0)
Income       : 58,700.00
Spending     : 40,757.65
Net          : 17,942.35
Savings rate : 30.6% of income

Spending by category
  Housing          19,500.00  (47.8%)
  Shopping          6,482.26  (15.9%)
  Transport         3,858.18  (9.5%)
  ...

By month
  2026-10  in  18,500.00  out  12,869.24  net   5,630.76
  2026-11  in  21,700.00  out  14,901.72  net   6,798.28
  2026-12  in  18,500.00  out  12,986.69  net   5,513.31
```

Pipe your own export in: `cat statement.csv | python3 statement_analyzer.py - --json`

## Tests

```bash
python3 -m unittest discover -s tests -v   # 8 tests
```

## Roadmap

- Per-bank CSV column mapping presets
- Recurring-payment detection
- Category budgets with over/under warnings

> The sample statement is entirely fictional — any resemblance to a real account is coincidental. Run it on your own export locally; nothing is uploaded anywhere.

## License

MIT — see [LICENSE](LICENSE).
