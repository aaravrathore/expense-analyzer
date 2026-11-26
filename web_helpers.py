"""
Helper functions for the web interface (app.py).

They reuse the computation functions from expense_analyzer.py, so the web app
and the command-line program always give exactly the same numbers.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from expense_analyzer import (
    monthly_summary, category_totals, budget_report, make_suggestions,
)

STATUS_COLORS = {
    "OK": "#2E7D32",
    "WARNING": "#F9A825",
    "CRITICAL": "#EF6C00",
    "EXCEEDED": "#C62828",
}


def months_available(transactions):
    """Return the list of 'YYYY-MM' months that have data, newest first."""
    return sorted({t["date"][:7] for t in transactions}, reverse=True)


def make_chart(month, totals, budgets):
    """Return a matplotlib figure: spending vs budget per category."""
    categories = list(totals.keys())
    spent = [totals[c] for c in categories]
    budget_values = [budgets.get(c, 0) for c in categories]
    positions = range(len(categories))

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar([p - 0.2 for p in positions], spent, width=0.4,
           label="Spent", color="#2E7D32")
    ax.bar([p + 0.2 for p in positions], budget_values, width=0.4,
           label="Budget", color="#BDBDBD")
    ax.set_xticks(list(positions))
    ax.set_xticklabels(categories, rotation=30)
    ax.set_ylabel("Amount (Rs)")
    ax.set_title(f"Spending vs Budget - {month}")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def build_report_text(transactions, budgets, month):
    """Return the monthly report as a string (same layout as the CLI report)."""
    summary = monthly_summary(transactions, month)
    totals = category_totals(transactions, month)
    rows = budget_report(totals, budgets)
    lines = [
        f"MONTHLY EXPENSE REPORT - {month}",
        "=" * 40,
        f"Total income  : Rs {summary['income']:.2f}",
        f"Total expense : Rs {summary['expense']:.2f}",
        f"Savings       : Rs {summary['savings']:.2f}",
        "",
        "Spending by category:",
    ]
    for category, amount in totals.items():
        lines.append(f"  {category:<15} Rs {amount:.2f}")
    lines += ["", "Budget status:"]
    for category, spent, budget, percent, status in rows:
        lines.append(f"  {category:<15} {spent:.2f} / {budget:.2f} "
                     f"({percent}%) {status}")
    lines += ["", "Suggestions:"]
    for tip in make_suggestions(summary, totals, rows):
        lines.append(f"  - {tip}")
    return "\n".join(lines) + "\n"
