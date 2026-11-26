"""
Personal Expense and Budget Analyzer - web interface (Streamlit)

Run locally:   streamlit run app.py
All the real work (validation, totals, alerts, suggestions) is done by the
functions in expense_analyzer.py - this file only draws the screen.

Each visitor gets their own copy of the data (kept in session_state), so one
person's entries never appear for another person. Use the Download buttons in
the sidebar to keep your data.
"""

import csv
import io
import os
from datetime import date

import pandas as pd
import streamlit as st

import expense_analyzer as ea
from web_helpers import (STATUS_COLORS, build_report_text, make_chart,
                         months_available)

st.set_page_config(page_title="Expense & Budget Analyzer",
                   page_icon="💰", layout="wide")

# ---------------------------------------------------------------- data setup
HERE = os.path.dirname(os.path.abspath(__file__))
ea.TRANSACTION_FILE = os.path.join(HERE, "transactions.csv")
ea.BUDGET_FILE = os.path.join(HERE, "budgets.csv")

if "transactions" not in st.session_state:
    st.session_state.transactions = ea.load_transactions()
    st.session_state.budgets = ea.load_budgets()

transactions = st.session_state.transactions
budgets = st.session_state.budgets


def to_csv_text(header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


# -------------------------------------------------------------------- header
st.title("💰 Personal Expense and Budget Analyzer")
st.caption("2026CSAE100 · Computational Thinking and Programming · "
           "Bennett University")

# ------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Month")
    months = months_available(transactions) or [date.today().strftime("%Y-%m")]
    month = st.selectbox("Choose month", months)

    st.header("Your data")
    st.download_button(
        "⬇ Download transactions.csv",
        to_csv_text(ea.TRANSACTION_HEADER,
                    [[t["date"], t["type"], t["category"], t["amount"],
                      t["note"]] for t in transactions]),
        file_name="transactions.csv", mime="text/csv")
    st.download_button(
        "⬇ Download budgets.csv",
        to_csv_text(ea.BUDGET_HEADER, list(budgets.items())),
        file_name="budgets.csv", mime="text/csv")

    uploaded = st.file_uploader("Load your own transactions.csv", type="csv")
    if uploaded is not None and st.button("Use uploaded file"):
        rows, skipped = [], 0
        for row in csv.DictReader(io.StringIO(uploaded.getvalue().decode())):
            try:
                row["amount"] = float(row["amount"])
                date.fromisoformat(row["date"])
                if row["type"] not in ("income", "expense"):
                    raise ValueError
                rows.append(row)
            except (ValueError, KeyError, TypeError):
                skipped += 1          # damaged rows are skipped, as in the CLI
        st.session_state.transactions = rows
        st.success(f"Loaded {len(rows)} rows ({skipped} damaged rows skipped).")
        st.rerun()

    if st.button("Reset to sample data"):
        for key in ("transactions", "budgets"):
            del st.session_state[key]
        st.rerun()

# ---------------------------------------------------------------------- tabs
tab_dash, tab_add, tab_list, tab_budget, tab_report = st.tabs(
    ["📊 Dashboard", "➕ Add entry", "📋 Transactions",
     "🎯 Budgets", "📝 Report"])

summary = ea.monthly_summary(transactions, month)
totals = ea.category_totals(transactions, month)
rows = ea.budget_report(totals, budgets)

# ----------------------------------------------------------------- dashboard
with tab_dash:
    c1, c2, c3 = st.columns(3)
    c1.metric("Income", f"Rs {summary['income']:,.2f}")
    c2.metric("Expense", f"Rs {summary['expense']:,.2f}")
    c3.metric("Savings", f"Rs {summary['savings']:,.2f}")

    if not totals:
        st.info("No expenses recorded for this month.")
    else:
        left, right = st.columns([1, 1.4])
        with left:
            st.subheader("Spending by category")
            table = pd.DataFrame(
                [(c, a, a / summary["expense"] * 100)
                 for c, a in totals.items()],
                columns=["Category", "Amount (Rs)", "Share %"])
            st.dataframe(table.style.format(
                {"Amount (Rs)": "{:,.2f}", "Share %": "{:.1f}"}),
                hide_index=True, use_container_width=True)
        with right:
            st.pyplot(make_chart(month, totals, budgets))

        st.subheader("Budget status")
        for category, spent, budget, percent, status in rows:
            a, b = st.columns([1, 3])
            a.markdown(f"**{category}**  \n:gray[Rs {spent:,.0f} / "
                       f"{budget:,.0f}]")
            b.progress(min(percent / 100, 1.0),
                       text=f"{percent}% used · {status}")

        st.subheader("Suggestions")
        for tip in ea.make_suggestions(summary, totals, rows):
            st.write("• " + tip)

# ----------------------------------------------------------------- add entry
with tab_add:
    st.subheader("Add an income or expense")
    with st.form("add_form", clear_on_submit=True):
        kind = st.radio("Type", ["expense", "income"], horizontal=True)
        d = st.date_input("Date", value=date.today())
        category = st.selectbox("Category (expenses only)", ea.CATEGORIES)
        amount = st.number_input("Amount (Rs)", min_value=0.0,
                                 step=10.0, format="%.2f")
        note = st.text_input("Note (optional)")
        submitted = st.form_submit_button("Save entry")
    if submitted:
        if amount <= 0:
            st.error("Amount must be greater than zero.")   # same rule as CLI
        else:
            transactions.append({
                "date": d.strftime("%Y-%m-%d"), "type": kind,
                "category": category if kind == "expense" else "Income",
                "amount": round(amount, 2),
                "note": note.strip().replace(",", " ")})
            st.toast(f"Saved: {kind} of Rs {amount:.2f} on {d}", icon="✅")
            st.rerun()

# -------------------------------------------------------------- transactions
with tab_list:
    st.subheader(f"Transactions for {month}")
    data = sorted(ea.filter_by_month(transactions, month),
                  key=lambda t: t["date"])
    if data:
        st.dataframe(pd.DataFrame(data), hide_index=True,
                     use_container_width=True)
    else:
        st.info("No transactions found for this month.")

# ------------------------------------------------------------------- budgets
with tab_budget:
    st.subheader("Monthly budget per category")
    with st.form("budget_form"):
        cols = st.columns(2)
        new_budgets = {}
        for i, cat in enumerate(ea.CATEGORIES):
            new_budgets[cat] = cols[i % 2].number_input(
                cat, min_value=0.0, step=100.0,
                value=float(budgets.get(cat, 0.0)), format="%.2f")
        if st.form_submit_button("Save budgets"):
            budgets.clear()
            budgets.update({c: v for c, v in new_budgets.items() if v > 0})
            st.success("Budgets updated.")
            st.rerun()
    st.caption("A budget of 0 means no budget for that category.")

# -------------------------------------------------------------------- report
with tab_report:
    st.subheader(f"Monthly report - {month}")
    report = build_report_text(transactions, budgets, month)
    st.code(report, language=None)
    st.download_button("⬇ Download report (.txt)", report,
                       file_name=f"report_{month}.txt", mime="text/plain")
