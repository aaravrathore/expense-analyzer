"""
Personal Expense and Budget Analyzer
Course : Computational Thinking and Programming (2026CSAE100)
University : Bennett University

A menu-driven program that records income and expenses, stores them in CSV
files, analyses spending by category, compares it with a monthly budget,
gives rule-based budget alerts and draws a simple chart.

Files used
    transactions.csv : date, type, category, amount, note
    budgets.csv      : category, monthly_budget
"""

import csv
import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")          # draw to a file, no window needed
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------
TRANSACTION_FILE = "transactions.csv"
BUDGET_FILE = "budgets.csv"
TRANSACTION_HEADER = ["date", "type", "category", "amount", "note"]
BUDGET_HEADER = ["category", "monthly_budget"]

# Fixed list of expense categories (a list, so we can show a numbered menu)
CATEGORIES = ["Food", "Transport", "Rent", "Education",
              "Entertainment", "Shopping", "Health", "Other"]

# Budget alert thresholds (percent of budget used)
#   above 100  -> EXCEEDED   (over budget)
#   90 to 100  -> CRITICAL   (at or very near the limit)
#   70 to 90   -> WARNING
#   below 70   -> OK
WARNING_LIMIT = 70
CRITICAL_LIMIT = 90
EXCEEDED_LIMIT = 100


# ----------------------------------------------------------------------
# Input helpers (all of them keep asking until the input is valid)
# ----------------------------------------------------------------------
def get_valid_date(prompt):
    """Ask for a date as YYYY-MM-DD. Empty input means today."""
    while True:
        text = input(prompt).strip()
        if text == "":
            return datetime.today().strftime("%Y-%m-%d")
        try:
            return datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            print("  Invalid date. Please use the format YYYY-MM-DD.")


def get_valid_amount(prompt):
    """Ask for a positive number."""
    while True:
        text = input(prompt).strip()
        try:
            value = float(text)
        except ValueError:
            print("  Invalid amount. Please enter a number, e.g. 250 or 99.5")
            continue
        if value <= 0:
            print("  Amount must be greater than zero.")
            continue
        return round(value, 2)


def get_valid_month(prompt):
    """Ask for a month as YYYY-MM. Empty input means the current month."""
    while True:
        text = input(prompt).strip()
        if text == "":
            return datetime.today().strftime("%Y-%m")
        try:
            return datetime.strptime(text, "%Y-%m").strftime("%Y-%m")
        except ValueError:
            print("  Invalid month. Please use the format YYYY-MM.")


def choose_category():
    """Show a numbered list of categories and return the chosen one."""
    for number, name in enumerate(CATEGORIES, start=1):
        print(f"  {number}. {name}")
    while True:
        text = input("Choose category number: ").strip()
        if text.isdigit() and 1 <= int(text) <= len(CATEGORIES):
            return CATEGORIES[int(text) - 1]
        print(f"  Please enter a number from 1 to {len(CATEGORIES)}.")


# ----------------------------------------------------------------------
# File handling
# ----------------------------------------------------------------------
def ensure_files():
    """Create the CSV files with a header row if they do not exist."""
    if not os.path.exists(TRANSACTION_FILE):
        with open(TRANSACTION_FILE, "w", newline="") as f:
            csv.writer(f).writerow(TRANSACTION_HEADER)
    if not os.path.exists(BUDGET_FILE):
        with open(BUDGET_FILE, "w", newline="") as f:
            csv.writer(f).writerow(BUDGET_HEADER)


def load_transactions():
    """Read transactions.csv and return a list of dictionaries.
    Rows with bad data are skipped so one corrupt line cannot crash the app."""
    transactions = []
    try:
        with open(TRANSACTION_FILE, newline="") as f:
            for row in csv.DictReader(f):
                try:
                    row["amount"] = float(row["amount"])
                    datetime.strptime(row["date"], "%Y-%m-%d")
                    if row["type"] not in ("income", "expense"):
                        raise ValueError
                    transactions.append(row)
                except (ValueError, KeyError, TypeError):
                    print(f"  (Skipped a corrupt row: {row})")
    except FileNotFoundError:
        pass
    return transactions


def save_transaction(date, kind, category, amount, note):
    """Append one transaction to the CSV file."""
    with open(TRANSACTION_FILE, "a", newline="") as f:
        csv.writer(f).writerow([date, kind, category, amount, note])


def load_budgets():
    """Read budgets.csv and return a dictionary {category: budget}."""
    budgets = {}
    try:
        with open(BUDGET_FILE, newline="") as f:
            for row in csv.DictReader(f):
                try:
                    budgets[row["category"]] = float(row["monthly_budget"])
                except (ValueError, KeyError, TypeError):
                    continue
    except FileNotFoundError:
        pass
    return budgets


def save_budgets(budgets):
    """Write the whole budget dictionary back to budgets.csv."""
    with open(BUDGET_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(BUDGET_HEADER)
        for category, amount in budgets.items():
            writer.writerow([category, amount])


# ----------------------------------------------------------------------
# Computational features (pure functions: no input/print, easy to test)
# ----------------------------------------------------------------------
def filter_by_month(transactions, month):
    """Return only the transactions whose date starts with 'YYYY-MM'."""
    return [t for t in transactions if t["date"].startswith(month)]


def monthly_summary(transactions, month):
    """Return total income, total expense and savings for the month."""
    income = 0.0
    expense = 0.0
    for t in filter_by_month(transactions, month):
        if t["type"] == "income":
            income += t["amount"]
        else:
            expense += t["amount"]
    return {"income": income, "expense": expense, "savings": income - expense}


def category_totals(transactions, month):
    """Return {category: total spent} for the month, sorted highest first."""
    totals = {}
    for t in filter_by_month(transactions, month):
        if t["type"] == "expense":
            totals[t["category"]] = totals.get(t["category"], 0.0) + t["amount"]
    # sort the dictionary by value, biggest spending first
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def get_status(percent_used):
    """Convert 'percent of budget used' into an alert label."""
    if percent_used > EXCEEDED_LIMIT:
        return "EXCEEDED"
    elif percent_used >= CRITICAL_LIMIT:
        return "CRITICAL"
    elif percent_used >= WARNING_LIMIT:
        return "WARNING"
    else:
        return "OK"


def budget_report(totals, budgets):
    """Compare spending with budgets.
    Returns a list of (category, spent, budget, percent_used, status)."""
    rows = []
    for category, budget in budgets.items():
        spent = totals.get(category, 0.0)
        percent = (spent / budget) * 100 if budget > 0 else 0.0
        rows.append((category, spent, budget, round(percent, 1),
                     get_status(percent)))
    return rows


def make_suggestions(summary, totals, rows):
    """Rule-based suggestions from the month's numbers."""
    tips = []
    if summary["income"] > 0:
        rate = summary["savings"] / summary["income"] * 100
        if summary["savings"] < 0:
            tips.append("You spent more than you earned this month. "
                        "Cut non-essential spending first.")
        elif rate < 20:
            tips.append(f"Savings rate is {rate:.1f}%. "
                        "Try to save at least 20% of income.")
        else:
            tips.append(f"Good job! Savings rate is {rate:.1f}%.")
    if totals:
        top_cat = next(iter(totals))          # first key = highest spending
        share = totals[top_cat] / summary["expense"] * 100
        tips.append(f"Highest spending: {top_cat} "
                    f"(Rs {totals[top_cat]:.2f}, {share:.1f}% of expenses).")
    for category, spent, budget, percent, status in rows:
        if status == "EXCEEDED":
            tips.append(f"{category}: over budget by Rs {spent - budget:.2f}. "
                        "Reduce spending here.")
        elif status == "CRITICAL":
            tips.append(f"{category}: {percent}% of budget used. "
                        "At or very close to the limit.")
    return tips


# ----------------------------------------------------------------------
# Menu actions (these use input() and print())
# ----------------------------------------------------------------------
def add_transaction(kind):
    """Add one income or expense entry."""
    print(f"\n--- Add {kind} ---")
    date = get_valid_date("Date (YYYY-MM-DD, Enter for today): ")
    if kind == "expense":
        category = choose_category()
    else:
        category = "Income"
    amount = get_valid_amount("Amount (Rs): ")
    note = input("Note (optional): ").strip().replace(",", " ")
    save_transaction(date, kind, category, amount, note)
    print(f"  Saved: {kind} of Rs {amount:.2f} on {date}.")


def view_transactions():
    """Print all transactions of a chosen month in a table."""
    month = get_valid_month("Month (YYYY-MM, Enter for current): ")
    data = filter_by_month(load_transactions(), month)
    if not data:
        print(f"  No transactions found for {month}.")
        return
    data.sort(key=lambda t: t["date"])
    print(f"\nTransactions for {month}")
    print(f"{'Date':<12}{'Type':<9}{'Category':<15}{'Amount':>10}  Note")
    print("-" * 60)
    for t in data:
        print(f"{t['date']:<12}{t['type']:<9}{t['category']:<15}"
              f"{t['amount']:>10.2f}  {t['note']}")


def show_summary():
    """Print the monthly summary and the category-wise breakdown."""
    month = get_valid_month("Month (YYYY-MM, Enter for current): ")
    transactions = load_transactions()
    summary = monthly_summary(transactions, month)
    totals = category_totals(transactions, month)
    print(f"\n===== Summary for {month} =====")
    print(f"Total income  : Rs {summary['income']:.2f}")
    print(f"Total expense : Rs {summary['expense']:.2f}")
    print(f"Savings       : Rs {summary['savings']:.2f}")
    if not totals:
        print("No expenses recorded this month.")
        return
    print("\nSpending by category (highest first):")
    for category, amount in totals.items():
        share = amount / summary["expense"] * 100
        print(f"  {category:<15} Rs {amount:>9.2f}  ({share:.1f}%)")


def set_budget():
    """Set or update the monthly budget of one category."""
    print("\n--- Set monthly budget ---")
    category = choose_category()
    amount = get_valid_amount("Monthly budget (Rs): ")
    budgets = load_budgets()
    budgets[category] = amount
    save_budgets(budgets)
    print(f"  Budget for {category} set to Rs {amount:.2f}.")


def show_budget_status():
    """Compare spending with budgets and print alerts and suggestions."""
    month = get_valid_month("Month (YYYY-MM, Enter for current): ")
    transactions = load_transactions()
    budgets = load_budgets()
    if not budgets:
        print("  No budgets set yet. Use option 5 first.")
        return
    summary = monthly_summary(transactions, month)
    totals = category_totals(transactions, month)
    rows = budget_report(totals, budgets)
    print(f"\n===== Budget status for {month} =====")
    print(f"{'Category':<15}{'Spent':>10}{'Budget':>10}{'Used%':>8}  Status")
    print("-" * 55)
    for category, spent, budget, percent, status in rows:
        print(f"{category:<15}{spent:>10.2f}{budget:>10.2f}"
              f"{percent:>8.1f}  {status}")
    print("\nSuggestions:")
    for tip in make_suggestions(summary, totals, rows):
        print(f"  - {tip}")


def draw_chart(month, totals, budgets):
    """Save a bar chart of spending (and budget where set) as a PNG file."""
    categories = list(totals.keys())
    spent = [totals[c] for c in categories]
    budget_values = [budgets.get(c, 0) for c in categories]
    positions = range(len(categories))

    plt.figure(figsize=(9, 5))
    plt.bar([p - 0.2 for p in positions], spent, width=0.4,
            label="Spent", color="#2E7D32")
    plt.bar([p + 0.2 for p in positions], budget_values, width=0.4,
            label="Budget", color="#BDBDBD")
    plt.xticks(list(positions), categories, rotation=30)
    plt.ylabel("Amount (Rs)")
    plt.title(f"Spending vs Budget - {month}")
    plt.legend()
    plt.tight_layout()
    filename = f"chart_{month}.png"
    plt.savefig(filename, dpi=120)
    plt.close()
    return filename


def show_chart():
    """Ask for a month and create the chart."""
    month = get_valid_month("Month (YYYY-MM, Enter for current): ")
    totals = category_totals(load_transactions(), month)
    if not totals:
        print("  No expenses to plot for this month.")
        return
    filename = draw_chart(month, totals, load_budgets())
    print(f"  Chart saved as {filename}")


def generate_report():
    """Write a complete monthly report to a text file."""
    month = get_valid_month("Month (YYYY-MM, Enter for current): ")
    transactions = load_transactions()
    budgets = load_budgets()
    summary = monthly_summary(transactions, month)
    totals = category_totals(transactions, month)
    rows = budget_report(totals, budgets)
    filename = f"report_{month}.txt"
    with open(filename, "w") as f:
        f.write(f"MONTHLY EXPENSE REPORT - {month}\n")
        f.write("=" * 40 + "\n")
        f.write(f"Total income  : Rs {summary['income']:.2f}\n")
        f.write(f"Total expense : Rs {summary['expense']:.2f}\n")
        f.write(f"Savings       : Rs {summary['savings']:.2f}\n\n")
        f.write("Spending by category:\n")
        for category, amount in totals.items():
            f.write(f"  {category:<15} Rs {amount:.2f}\n")
        f.write("\nBudget status:\n")
        for category, spent, budget, percent, status in rows:
            f.write(f"  {category:<15} {spent:.2f} / {budget:.2f} "
                    f"({percent}%) {status}\n")
        f.write("\nSuggestions:\n")
        for tip in make_suggestions(summary, totals, rows):
            f.write(f"  - {tip}\n")
    print(f"  Report saved as {filename}")


# ----------------------------------------------------------------------
# Main menu
# ----------------------------------------------------------------------
MENU = """
===== PERSONAL EXPENSE & BUDGET ANALYZER =====
1. Add expense
2. Add income
3. View transactions
4. Monthly summary
5. Set category budget
6. Budget status and suggestions
7. Show spending chart
8. Generate monthly report
9. Exit
"""


def main():
    ensure_files()
    actions = {
        "1": lambda: add_transaction("expense"),
        "2": lambda: add_transaction("income"),
        "3": view_transactions,
        "4": show_summary,
        "5": set_budget,
        "6": show_budget_status,
        "7": show_chart,
        "8": generate_report,
    }
    while True:
        print(MENU)
        choice = input("Enter your choice (1-9): ").strip()
        if choice == "9":
            print("Goodbye!")
            break
        if choice in actions:
            actions[choice]()
        else:
            print("  Invalid choice. Please enter a number from 1 to 9.")


if __name__ == "__main__":
    main()
