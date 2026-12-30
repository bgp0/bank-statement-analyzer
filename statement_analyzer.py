#!/usr/bin/env python3
"""Bank statement analyzer — turn a CSV statement into a spending summary.

Input CSV columns: date (YYYY-MM-DD), description, amount
(positive = money in, negative = money out). Standard library only.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import date

# Keyword rules, checked in order; first match wins. Lowercase substrings.
CATEGORY_RULES = [
    ("Income", ["salary", "payroll", "freelance payment", "interest"]),
    ("Groceries", ["supermarket", "grocery", "market", "bakery"]),
    ("Dining", ["restaurant", "cafe", "coffee", "pizza", "burger"]),
    ("Transport", ["metro", "bus", "taxi", "uber", "fuel", "parking"]),
    ("Utilities", ["electric", "water bill", "internet", "mobile bill", "gas bill"]),
    ("Housing", ["rent", "maintenance fee"]),
    ("Health", ["pharmacy", "clinic", "dentist", "gym"]),
    ("Entertainment", ["cinema", "streaming", "concert", "game store"]),
    ("Shopping", ["clothing", "electronics", "bookstore", "online store"]),
]


def categorize(description):
    text = description.lower()
    for category, keywords in CATEGORY_RULES:
        if any(k in text for k in keywords):
            return category
    return "Other"


def parse_rows(rows):
    """rows: iterable of dicts with date/description/amount. Returns
    (transactions, skipped_count). Bad rows are counted, not fatal."""
    transactions, skipped = [], 0
    for row in rows:
        try:
            when = date.fromisoformat((row.get("date") or "").strip())
            amount = float((row.get("amount") or "").strip().replace(",", ""))
            description = (row.get("description") or "").strip()
            if not description:
                raise ValueError("empty description")
        except (ValueError, AttributeError):
            skipped += 1
            continue
        transactions.append({
            "date": when,
            "description": description,
            "amount": round(amount, 2),
            "category": categorize(description),
        })
    transactions.sort(key=lambda t: t["date"])
    return transactions, skipped


def summarize(transactions):
    income = round(sum(t["amount"] for t in transactions if t["amount"] > 0), 2)
    spending = round(-sum(t["amount"] for t in transactions if t["amount"] < 0), 2)
    by_category = defaultdict(float)
    by_month = defaultdict(lambda: {"income": 0.0, "spending": 0.0})
    for t in transactions:
        month = t["date"].strftime("%Y-%m")
        if t["amount"] < 0:
            by_category[t["category"]] += -t["amount"]
            by_month[month]["spending"] += -t["amount"]
        else:
            by_month[month]["income"] += t["amount"]
    return {
        "transactions": len(transactions),
        "income": income,
        "spending": spending,
        "net": round(income - spending, 2),
        "savings_rate_pct": round((income - spending) / income * 100, 1) if income else None,
        "by_category": {k: round(v, 2) for k, v in
                        sorted(by_category.items(), key=lambda kv: -kv[1])},
        "by_month": {m: {"income": round(v["income"], 2),
                         "spending": round(v["spending"], 2),
                         "net": round(v["income"] - v["spending"], 2)}
                     for m, v in sorted(by_month.items())},
        "largest_expenses": [
            {"date": t["date"].isoformat(), "description": t["description"],
             "amount": t["amount"], "category": t["category"]}
            for t in sorted((t for t in transactions if t["amount"] < 0),
                            key=lambda t: t["amount"])[:5]
        ],
    }


def monthly_chart_svg(by_month, width=720, height=320):
    """Grouped bar chart (income vs spending per month) as a standalone SVG."""
    months = list(by_month)
    peak = max([max(v["income"], v["spending"]) for v in by_month.values()] + [1])
    pad_l, pad_b, pad_t = 56, 36, 28
    plot_w, plot_h = width - pad_l - 16, height - pad_b - pad_t
    group_w = plot_w / max(len(months), 1)
    bar_w = min(34, group_w / 3)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" font-family="sans-serif">',
             f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
             f'<text x="{width/2}" y="18" text-anchor="middle" font-size="15" '
             f'font-weight="bold" fill="#1f2937">Monthly income vs spending</text>']
    for frac in (0, 0.5, 1):
        y = pad_t + plot_h * (1 - frac)
        parts.append(f'<line x1="{pad_l}" y1="{y:.0f}" x2="{width-16}" y2="{y:.0f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{pad_l-6}" y="{y+4:.0f}" text-anchor="end" font-size="11" '
                     f'fill="#6b7280">{peak*frac:,.0f}</text>')
    for i, month in enumerate(months):
        cx = pad_l + group_w * i + group_w / 2
        for j, (key, color) in enumerate((("income", "#16a34a"), ("spending", "#dc2626"))):
            value = by_month[month][key]
            h = plot_h * value / peak
            x = cx - bar_w - 2 + j * (bar_w + 4)
            parts.append(f'<rect x="{x:.0f}" y="{pad_t+plot_h-h:.0f}" width="{bar_w:.0f}" '
                         f'height="{h:.0f}" rx="3" fill="{color}"/>')
        parts.append(f'<text x="{cx:.0f}" y="{height-14}" text-anchor="middle" '
                     f'font-size="12" fill="#374151">{month}</text>')
    parts.append(f'<rect x="{pad_l}" y="{height-32}" width="12" height="12" fill="#16a34a"/>'
                 f'<text x="{pad_l+17}" y="{height-21}" font-size="12" fill="#374151">Income</text>'
                 f'<rect x="{pad_l+92}" y="{height-32}" width="12" height="12" fill="#dc2626"/>'
                 f'<text x="{pad_l+109}" y="{height-21}" font-size="12" fill="#374151">Spending</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def print_report(summary, skipped):
    print(f"Transactions : {summary['transactions']}  (skipped rows: {skipped})")
    print(f"Income       : {summary['income']:,.2f}")
    print(f"Spending     : {summary['spending']:,.2f}")
    print(f"Net          : {summary['net']:,.2f}")
    if summary["savings_rate_pct"] is not None:
        print(f"Savings rate : {summary['savings_rate_pct']}% of income")
    print("\nSpending by category")
    for category, total in summary["by_category"].items():
        share = total / summary["spending"] * 100 if summary["spending"] else 0
        print(f"  {category:<15} {total:>10,.2f}  ({share:.1f}%)")
    print("\nBy month")
    for month, v in summary["by_month"].items():
        print(f"  {month}  in {v['income']:>10,.2f}  out {v['spending']:>10,.2f}  net {v['net']:>10,.2f}")
    print("\nLargest expenses")
    for t in summary["largest_expenses"]:
        print(f"  {t['date']}  {t['description']:<28} {t['amount']:>10,.2f}  [{t['category']}]")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Summarize a bank statement CSV (date,description,amount).")
    parser.add_argument("file", help="statement CSV file, or - for stdin")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--chart", metavar="PATH",
                        help="also write a monthly income/spending SVG chart to PATH")
    args = parser.parse_args(argv)

    try:
        if args.file == "-":
            rows = list(csv.DictReader(sys.stdin))
        else:
            with open(args.file, newline="", encoding="utf-8-sig") as fh:
                rows = list(csv.DictReader(fh))
    except OSError as exc:
        print(f"error: cannot read {args.file}: {exc.strerror or exc}", file=sys.stderr)
        return 2

    transactions, skipped = parse_rows(rows)
    if not transactions:
        print("error: no valid transactions found (expected date,description,amount)",
              file=sys.stderr)
        return 2
    summary = summarize(transactions)
    summary["skipped_rows"] = skipped

    if args.chart:
        with open(args.chart, "w", encoding="utf-8") as fh:
            fh.write(monthly_chart_svg(summary["by_month"]))
        print(f"chart written to {args.chart}", file=sys.stderr)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print_report(summary, skipped)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
