"""Streamlit interface for PocketWise."""
from datetime import date, datetime
from html import escape
from math import ceil
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import database as db

VERSION = "1.0"
CURRENCY = "₹"
INR_AMOUNT = "Amount (INR)"
INCOME_BLUE = "#284F9B"
EXPENSE_BLUE = "#94B3EF"
PALETTE = ["#284F9B", "#6586CD", "#90AFEB", "#4B75BD", "#5C7E9F", "#8F9FCB", "#B1C4E9"]


def money(cents):
    sign = "-" if cents < 0 else ""
    units, fraction = divmod(abs(int(cents)), 100)
    digits = str(units)
    groups = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        groups.insert(0, digits[-2:])
        digits = digits[:-2]
    return f"{sign}{CURRENCY}{','.join(groups)}.{fraction:02d}"


def decimal_amount(cents):
    units, fraction = divmod(int(cents), 100)
    return f"{units}.{fraction:02d}"


def totals(rows):
    amounts = rows.groupby("kind")["amount_cents"].sum()
    return int(amounts.get("Income", 0)), int(amounts.get("Expense", 0))


def summary_cards(rows):
    income, expenses = totals(rows)
    with st.container(key="pw_overview"):
        cards = (
            (":material/south_west: Total income", income),
            (":material/north_east: Total expenses", expenses),
            (":material/account_balance_wallet: Available balance", income - expenses),
        )
        for column, (label, value) in zip(st.columns(3), cards):
            column.metric(label, money(value))


def month_options(rows):
    return sorted({date.today().strftime("%Y-%m"), *rows["date"].str[:7]}, reverse=True)


def month_label(value):
    return date.fromisoformat(f"{value}-01").strftime("%B %Y")


def show_chart(figure, height):
    figure.update_layout(
        height=height, margin=dict(l=8, r=12, t=12, b=12),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(color="#52637C", size=12),
        legend=dict(orientation="h", title_text="", y=1.05, x=0),
        hoverlabel=dict(bgcolor="#142748", font_color="#FFFFFF"),
        separators=".,",
    )
    st.plotly_chart(figure, width="stretch", theme=None, config={"displayModeBar": False, "scrollZoom": False})


def month_axis(figure):
    figure.update_xaxes(title=None, tickformat="%b %Y", automargin=True, showgrid=False)
    figure.update_yaxes(
        title=None, tickprefix=CURRENCY, rangemode="tozero",
        gridcolor="#E6EDF7", automargin=True, separatethousands=True,
    )


def dashboard(rows):
    now = datetime.now()
    today = f"{now:%A}, {now.day} {now:%B %Y}"
    greeting = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 18 else "Good evening"
    with st.container(key="pw_welcome"):
        st.html(f'<p class="pw-date">{today}</p>')
        st.title(f"{greeting}, welcome to PocketWise")
        st.caption("See what came in, what went out, and what you have available.")
    with st.container(key="pw_period"):
        scope = st.selectbox(
            "Summary period", ["All time", *month_options(rows)],
            format_func=lambda value: value if value == "All time" else month_label(value),
        )
    visible = rows if scope == "All time" else rows[rows["date"].str.startswith(scope)]
    summary_cards(visible)

    end_month = scope if scope != "All time" else month_options(rows)[0]
    months = pd.period_range(end=end_month, periods=6, freq="M").astype(str)
    categories = category_totals(visible)
    with st.container(key="pw_charts"):
        cashflow, spending = st.columns([1.65, 1])
        with cashflow.container(border=True, key="pw_cashflow"):
            st.subheader("Monthly income and expenses")
            st.caption(f"Six months through {month_label(end_month)}")
            if rows.empty:
                st.info("Add a transaction to see your cash flow.")
            else:
                monthly_comparison(rows, months, height=315, compact=True)
        with spending.container(border=True, key="pw_breakdown"):
            st.subheader("Spending by category")
            st.caption("All recorded expenses" if scope == "All time" else month_label(scope))
            if categories.empty:
                st.info("No expenses in this period.")
            else:
                category_chart(categories, height=195)
                legend = [
                    (
                        f'<div class="pw-category"><span class="pw-swatch" '
                        f'style="background:{item.Color}" aria-hidden="true"></span>'
                        f'<span>{escape(item.Category)}<small>{item.Formatted}</small></span>'
                        f'<b>{item.Share:.1%}</b></div>'
                    )
                    for item in categories.itertuples(index=False)
                ]
                st.html("".join(legend))

    spending_trend(rows, months, end_month)


def spending_trend(rows, months, end_month):
    with st.container(border=True, key="pw_trend"):
        st.subheader("Monthly spending trend")
        if not rows["kind"].eq("Expense").any():
            st.info("Add an expense to see your spending over time.")
            return
        spending = rows[rows["kind"] == "Expense"].groupby(rows["date"].str[:7])["amount_cents"].sum()
        spending = spending.reindex(months, fill_value=0)
        st.caption(f"Six months through {month_label(end_month)}")
        trend = go.Figure(go.Scatter(
            x=[f"{month}-01" for month in months], y=spending / 100,
            mode="lines+markers", line=dict(color=INCOME_BLUE, width=3),
            fill="tozeroy", fillcolor="rgba(103,149,217,0.17)",
            customdata=spending.map(money),
            hovertemplate="%{x|%B %Y}<br>%{customdata}<extra></extra>",
        ))
        month_axis(trend)
        trend.update_xaxes(type="date", dtick="M1", tickformat="%b")
        show_chart(trend, 230)


def transaction_form(record=None):
    prefix = f"add_{st.session_state.get('add_form_version', 0)}" if record is None else f"edit_{record['id']}"
    with st.form(prefix):
        type_column, amount_column = st.columns(2, gap="medium")
        kind = type_column.radio(
            "Type", db.KINDS, index=db.KINDS.index(record["kind"]) if record else 1,
            horizontal=True,
        )
        amount = amount_column.text_input(
            f"Amount ({CURRENCY})", value=decimal_amount(record["amount_cents"]) if record else "",
            placeholder="0.00",
        )
        date_column, category_column = st.columns(2, gap="medium")
        day = date_column.date_input(
            "Date", date.fromisoformat(record["date"]) if record else date.today(),
            min_value=date(1900, 1, 1), max_value=date(2100, 12, 31),
        )
        category = category_column.selectbox(
            "Category", db.CATEGORIES,
            index=db.CATEGORIES.index(record["category"]) if record else 0,
        )
        description = st.text_input(
            "Description (optional)", value=record["description"] if record else "", max_chars=200
        )
        submitted = st.form_submit_button("Save changes" if record else "Add transaction", type="primary")
    if submitted:
        try:
            db.save_transaction(kind, amount, day, category, description, record["id"] if record else None)
        except ValueError as error:
            st.error(str(error))
        else:
            if record is None:
                st.session_state.add_form_version = st.session_state.get('add_form_version', 0) + 1
            st.session_state.notice = "Transaction updated." if record else "Transaction added."
            st.rerun()


def csv_data(history):
    export = history.copy()
    export[INR_AMOUNT] = export[INR_AMOUNT].map(decimal_amount)
    # Keep descriptions that resemble spreadsheet formulas as plain text on export.
    export["Description"] = export["Description"].map(
        lambda value: "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value
    )
    return export.to_csv(index=False)


def transactions(rows):
    st.title("Transactions")
    st.caption("Record income and expenses, or manage your transaction history.")
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    with st.container(border=True, key="pw_add"):
        st.subheader("Add a transaction")
        transaction_form()
    with st.container(border=True, key="pw_history"):
        transaction_history(rows)


def transaction_history(rows):
    st.subheader("Transaction history")
    if rows.empty:
        st.info("Your recorded transactions will appear here.")
        return

    history = rows[["date", "kind", "category", "description"]].rename(
        columns={"date": "Date", "kind": "Type", "category": "Category", "description": "Description"}
    )
    history.insert(2, INR_AMOUNT, rows["amount_cents"])
    display = history.copy()
    display["Date"] = pd.to_datetime(display["Date"]).dt.date
    display[INR_AMOUNT] = display[INR_AMOUNT] / 100
    styles = {
        "Income": "background-color: #E7F4EF; color: #195849; font-weight: 600",
        "Expense": "background-color: #EBF2FD; color: #274C82; font-weight: 600",
    }
    st.dataframe(
        display.style.map(styles.get, subset=["Type"]).format(
            {INR_AMOUNT: lambda value: money(round(value * 100))}
        ),
        hide_index=True, width="stretch",
        column_config={
            "Date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
            INR_AMOUNT: st.column_config.NumberColumn(INR_AMOUNT),
            "Description": st.column_config.TextColumn("Description", width="medium"),
        },
    )

    st.download_button(
        "Download CSV", csv_data(history), "pocketwise-transactions.csv",
        mime="text/csv", on_click="ignore",
    )

    with st.expander("Manage a transaction"):
        records = rows.set_index("id", drop=False).to_dict("index")

        def label(transaction_id):
            item = records[transaction_id]
            name = item["description"] or item["category"]
            return f"{item['date']} · {item['kind']} · {money(item['amount_cents'])} · {name} (#{transaction_id})"

        selected = st.selectbox(
            "Choose a transaction", list(records), index=None, format_func=label,
        )
        if selected is None:
            return
        action = st.radio("Action", ("Edit", "Delete"), horizontal=True, key=f"action_{selected}")
        if action == "Edit":
            transaction_form(records[selected])
            return
        st.caption(label(selected))
        with st.form(f"delete_{selected}"):
            confirmed = st.checkbox("Confirm deletion")
            delete = st.form_submit_button("Delete transaction")
        if delete:
            if confirmed:
                db.delete_transaction(selected)
                st.session_state.notice = "Transaction deleted."
                st.rerun()
            else:
                st.warning("Check Confirm deletion before deleting.")


def monthly_comparison(rows, months, height, compact=False):
    monthly = rows.assign(month=rows["date"].str[:7]).groupby(["month", "kind"])["amount_cents"].sum()
    grid = pd.MultiIndex.from_product([months, db.KINDS], names=["month", "kind"])
    comparison = monthly.reindex(grid, fill_value=0).reset_index()
    comparison["Month"] = pd.to_datetime(comparison["month"], format="%Y-%m")
    comparison["Display"] = comparison["amount_cents"].map(money)
    comparison["Amount"] = comparison["amount_cents"] / 100
    bars = px.bar(
        comparison, x="Month", y="Amount", color="kind", barmode="group",
        color_discrete_map={"Income": INCOME_BLUE, "Expense": EXPENSE_BLUE},
        labels={"kind": "Type"}, custom_data=["Display"],
    )
    month_axis(bars)
    bars.update_xaxes(
        tick0=f"{months[0]}-01", dtick=f"M{ceil(len(months) / 6)}",
        tickformat="%b" if compact else "%b %Y",
    )
    bars.update_layout(bargap=0.36, bargroupgap=0.08)
    bars.update_traces(marker_line_width=0, hovertemplate="%{x|%B %Y}<br>%{customdata[0]}")
    show_chart(bars, height)

def category_totals(rows):
    expenses = rows[rows["kind"] == "Expense"]
    totals_by_category = expenses.groupby("category")["amount_cents"].sum().sort_values(ascending=False)
    spending_total = int(totals_by_category.sum())
    breakdown = totals_by_category.rename_axis("Category").reset_index(name="Cents")
    breakdown["Share"] = breakdown["Cents"] / spending_total
    breakdown["Formatted"] = breakdown["Cents"].map(money)
    breakdown["Color"] = breakdown["Category"].map(dict(zip(db.CATEGORIES, PALETTE)))

    return breakdown


def category_chart(breakdown, height):
    pie = go.Figure(go.Pie(
        labels=breakdown["Category"], values=breakdown["Cents"], hole=0.68,
        marker=dict(colors=breakdown["Color"], line=dict(color="white", width=2)),
        customdata=breakdown["Formatted"], texttemplate="%{percent:.1%}",
        textposition="outside", automargin=True, showlegend=False,
        hovertemplate="%{label}<br>%{customdata} · %{percent}<extra></extra>",
    ))
    pie.update_layout(annotations=[dict(
        text="Total spent<br><b>" + money(breakdown["Cents"].sum()) + "</b>",
        x=0.5, y=0.5, showarrow=False, font=dict(size=13, color="#142748"),
    )])
    show_chart(pie, height)


def analytics(rows):
    st.title("Analytics")
    st.caption("Compare your cash flow and see where your spending goes.")
    if rows.empty:
        st.info("Add transactions to see your monthly trends and spending breakdown.")
        return

    # Include months without activity so the comparison shows gaps accurately.
    months = pd.period_range(rows["date"].min()[:7], rows["date"].max()[:7], freq="M").astype(str)
    with st.container(border=True, key="pw_cashflow"):
        st.subheader("Monthly income and expenses")
        monthly_comparison(rows, months, height=330)

    expenses = rows[rows["kind"] == "Expense"]
    breakdown = category_totals(rows)
    with st.container(border=True, key="pw_breakdown"):
        st.subheader("Spending by category")
        if breakdown.empty:
            st.info("Record an expense to see a category breakdown and spending insights.")
            return
        chart, detail = st.columns(2)
        with chart:
            category_chart(breakdown, height=275)
        with detail:
            table = breakdown[["Category", "Formatted", "Share"]].rename(columns={"Formatted": "Spent"})
            st.dataframe(
                table.assign(Share=table["Share"].map("{:.1%}".format)),
                hide_index=True, width="stretch",
            )

    spending_insights(expenses, breakdown)


def spending_insights(expenses, breakdown):
    largest = int(breakdown["Cents"].iloc[0])
    leaders = list(breakdown.loc[breakdown["Cents"] == largest, "Category"])
    tied = len(leaders) > 1
    st.subheader("Spending insights")
    leading, biggest, frequency = st.columns(3)
    notes = (
        (leading, "Top categories" if tied else "Top category", ", ".join(leaders),
         f"{money(largest)} · {breakdown['Share'].iloc[0]:.1%} of spending" + (" each" if tied else "")),
        (biggest, "Largest expense", money(expenses["amount_cents"].max()), ""),
        (frequency, "Recorded expenses", f"{len(expenses):,}", ""),
    )
    for column, label, value, note in notes:
        with column.container(border=True, key=f"pw_insights_{label.lower().replace(' ', '_')}"):
            st.caption(label)
            st.markdown(f"**{value}**")
            if note:
                st.caption(note)


def main():
    st.set_page_config(page_title="PocketWise", page_icon=":material/account_balance_wallet:", layout="wide")
    stylesheet = Path(__file__).parent / "assets" / "pocketwise.css"
    if stylesheet.is_file():
        st.html(stylesheet)
    with st.sidebar:
        st.html(
            '<div class="pw-brand"><span class="pw-logo" aria-hidden="true">PW</span>'
            '<div><strong>PocketWise</strong><small>Personal finance tracker</small></div></div>'
        )
        page = st.radio(
            "Navigation", ("Dashboard", "Transactions", "Analytics"),
            label_visibility="collapsed",
        )
        st.html(f'<footer class="pw-version">PocketWise v{VERSION}</footer>')
    try:
        db.initialize()
        records = db.list_transactions()
        rows = pd.DataFrame.from_records(
            records, columns=["id", "kind", "amount_cents", "date", "category", "description"]
        )
        rows["date"] = rows["date"].astype("string")
        {"Dashboard": dashboard, "Transactions": transactions, "Analytics": analytics}[page](rows)
    except sqlite3.Error:
        st.error("PocketWise could not access the database. Check that the app folder is writable and try again.")


if __name__ == "__main__":
    main()
