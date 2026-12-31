# PocketWise

PocketWise is a lightweight personal finance tracker built with Python. Record income and expenses, see where your money goes, and keep your records in a local SQLite database.

## Features

- **Dashboard** — income, expenses, and balance for all time or a selected month, plus a six-month spending trend, monthly comparison, and category breakdown.
- **Transactions** — add, edit, and delete records with a type, amount, date, category, and optional description.
- **Categories** — Food, Education, Transportation, Shopping, Entertainment, Healthcare, and Other.
- **Analytics** — monthly income and expense comparison, a spending breakdown by category, and insights from recorded expenses.
- **Data** — automatic local persistence and CSV export from the Transactions page.

## Technologies

| Tool | Role |
| --- | --- |
| Python | Application logic and validation |
| Streamlit | Dashboard, navigation, and transaction forms |
| SQLite | Local transaction storage |
| Pandas | Monthly summaries, category totals, and CSV export |
| Plotly | Interactive bar and donut charts |

## Installation and usage

Install Python 3.11 or later. Run these commands from the PocketWise folder.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If your Python installation uses `python` instead of `py`, use it for the first command.

### macOS and Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Streamlit prints the local address, usually `http://localhost:8501`. Open it and choose **Transactions** to add your first record. Enter amounts in Indian rupees (₹), using a period as the decimal separator. CSV exports use an Amount (INR) column with numeric values. Existing records retain their amounts and are displayed as INR, with no exchange-rate conversion. Deletion requires the confirmation checkbox.

The app creates `pocketwise.sqlite3` beside the source files on first run. Keep the file to preserve your records across restarts. You can set `POCKETWISE_DB_PATH` to use a separate database for demonstrations or testing.

## Screenshots

| View | Placeholder |
| --- | --- |
| Dashboard | Add a screenshot showing the summary cards and month selector. |
| Transactions | Add a screenshot showing the form and history using fictional records. |
| Analytics | Add a screenshot showing the monthly comparison and category breakdown. |

## Project structure

```text
PocketWise/
├── app.py                 Streamlit pages, calculations, and charts
├── database.py            SQLite schema, validation, and transaction operations
├── requirements.txt      Python dependencies

└── README.md             Setup, usage, and project overview
```

The database stores amounts as integer cents. Pandas aggregates those integers, and the app formats the results as currency for display. Each successful edit triggers a Streamlit rerun, which reads the latest records from SQLite.

## Future improvements

- Add optional monthly category budgets.
- Add date and category filters to transaction history.
