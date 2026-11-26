# Personal Expense and Budget Analyzer

2026CSAE100 · Computational Thinking and Programming · Bennett University

A Python program that records income and expenses, analyses spending by category,
compares it with monthly budgets, gives alerts (OK / WARNING / CRITICAL / EXCEEDED),
rule-based suggestions, a chart and a monthly report.

It runs in **two ways** using the same logic file:

| Way | Command |
|---|---|
| Web interface (Streamlit) | `streamlit run app.py` |
| Menu in the terminal | `python expense_analyzer.py` |

**Live app:** _paste your Streamlit link here after deploying_

## Run on your computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
python test_expense_analyzer.py     # 11 of 11 tests should pass
```

## Files

| File | Purpose |
|---|---|
| `app.py` | Web interface (tabs: Dashboard, Add entry, Transactions, Budgets, Report) |
| `expense_analyzer.py` | All the logic: validation, CSV handling, totals, alerts, suggestions |
| `web_helpers.py` | Chart and report helpers for the web app |
| `transactions.csv`, `budgets.csv` | Sample data (Oct-Nov 2026) |
| `test_expense_analyzer.py` | Test cases |
| `docs/` | Report, slides, screenshots |

## Team

Aarav Rathore (S26CSEU3587) · Arya Mishra (S26CSEU3567) · Siddhi Soni (S26CSEU3540) ·
Pratik Vishal (S26CSEU3525) · Sahil (S26CSEU3568)

## Note on data

On the web app every visitor starts with the sample data and gets a private copy.
Use the **Download** buttons in the sidebar to keep your data.
