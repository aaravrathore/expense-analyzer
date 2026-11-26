"""
Simple test script for the Expense Analyzer.
Run with:  python test_expense_analyzer.py
Each test prints the input, expected output, actual output and PASS/FAIL.
"""

import contextlib
import io
import os
import tempfile
from unittest.mock import patch

import expense_analyzer as ea

results = []


def record(number, description, expected, actual):
    """Compare expected and actual, print one line and remember the result."""
    ok = expected == actual
    results.append(ok)
    print(f"Test {number}: {description}")
    print(f"   Expected : {expected}")
    print(f"   Actual   : {actual}")
    print(f"   Result   : {'PASS' if ok else 'FAIL'}\n")


def run_with_inputs(function, inputs):
    """Run a function while feeding it fake keyboard input (silent output)."""
    with patch("builtins.input", side_effect=inputs):
        with contextlib.redirect_stdout(io.StringIO()):
            return function()


# ---- Sample data used by the pure-function tests ----------------------
sample = [
    {"date": "2026-11-01", "type": "income", "category": "Income", "amount": 10000.0, "note": ""},
    {"date": "2026-11-02", "type": "expense", "category": "Rent", "amount": 4500.0, "note": ""},
    {"date": "2026-11-03", "type": "expense", "category": "Food", "amount": 500.0, "note": ""},
    {"date": "2026-11-05", "type": "expense", "category": "Food", "amount": 250.0, "note": ""},
    {"date": "2026-10-05", "type": "expense", "category": "Food", "amount": 999.0, "note": ""},
]

# Test 1 - normal: monthly summary
summary = ea.monthly_summary(sample, "2026-11")
record(1, "Monthly summary (normal case)",
       {"income": 10000.0, "expense": 5250.0, "savings": 4750.0}, summary)

# Test 2 - normal: category totals sorted highest first
record(2, "Category totals sorted highest first",
       {"Rent": 4500.0, "Food": 750.0}, ea.category_totals(sample, "2026-11"))

# Test 3 - boundary: exactly 100% of budget is CRITICAL, not EXCEEDED
rows = ea.budget_report({"Rent": 4500.0}, {"Rent": 4500.0})
record(3, "Boundary: spending exactly equals budget (100%)",
       "CRITICAL", rows[0][4])

# Test 4 - boundary: just over budget
rows = ea.budget_report({"Food": 1501.0}, {"Food": 1500.0})
record(4, "Boundary: spending Rs 1 above budget",
       "EXCEEDED", rows[0][4])

# Test 5 - boundary: month with no data
record(5, "Special case: month with no transactions",
       {"income": 0.0, "expense": 0.0, "savings": 0.0},
       ea.monthly_summary(sample, "2026-01"))

# Test 6 - alert levels
levels = [ea.get_status(p) for p in (0, 69.9, 70, 89.9, 90, 100, 100.1)]
record(6, "Alert levels at 0, 69.9, 70, 89.9, 90, 100, 100.1 percent",
       ["OK", "OK", "WARNING", "WARNING", "CRITICAL", "CRITICAL", "EXCEEDED"],
       levels)

# Test 7 - invalid: amount text, negative, zero, then valid
value = run_with_inputs(lambda: ea.get_valid_amount("Amount: "),
                        ["abc", "-50", "0", "250"])
record(7, "Invalid amounts 'abc', '-50', '0' then '250'", 250.0, value)

# Test 8 - invalid: bad dates, then valid
value = run_with_inputs(lambda: ea.get_valid_date("Date: "),
                        ["31-13-2026", "2026-02-30", "hello", "2026-11-05"])
record(8, "Invalid dates '31-13-2026', '2026-02-30', 'hello' then '2026-11-05'",
       "2026-11-05", value)

# Test 9 - invalid: bad category number, then valid
value = run_with_inputs(ea.choose_category, ["0", "99", "abc", "2"])
record(9, "Invalid category numbers '0', '99', 'abc' then '2'",
       "Transport", value)

# Test 10 - file handling: corrupt rows are skipped, good rows are kept
original_dir = os.getcwd()
with tempfile.TemporaryDirectory() as folder:
    os.chdir(folder)
    with open("transactions.csv", "w") as f:
        f.write("date,type,category,amount,note\n")
        f.write("2026-11-01,expense,Food,100,ok\n")
        f.write("2026-11-02,expense,Food,notanumber,bad amount\n")
        f.write("bad-date,expense,Food,50,bad date\n")
        f.write("2026-11-03,gift,Food,50,bad type\n")
    with contextlib.redirect_stdout(io.StringIO()):
        loaded = ea.load_transactions()
    os.chdir(original_dir)
record(10, "CSV with 3 corrupt rows and 1 good row",
       1, len(loaded))

# Test 11 - save and reload a transaction through the real CSV functions
with tempfile.TemporaryDirectory() as folder:
    os.chdir(folder)
    ea.ensure_files()
    ea.save_transaction("2026-11-10", "expense", "Food", 120.0, "test")
    loaded = ea.load_transactions()
    os.chdir(original_dir)
record(11, "Save one expense to CSV and read it back",
       ("2026-11-10", "Food", 120.0), (loaded[0]["date"], loaded[0]["category"], loaded[0]["amount"]))

print("=" * 50)
print(f"{sum(results)} of {len(results)} tests passed")
