# PocketWise

A simple personal finance tracker. Note down what you earn and what you spend, and see where your money is going.

It's built with Python and Streamlit, works in rupees (₹), and keeps your records in a small SQLite file on your own computer. There's no account to create and no API key to set up.

## What you can do

**Dashboard**

- See your income, expenses and balance, for all time or for one month
- Compare income and expenses over six months
- Watch how your spending has moved over the same six months
- See which categories take the biggest share

**Transactions**

- Add, edit and delete entries, each with a type, amount, date, category and optional note
- Download your whole history as a CSV file

**Analytics**

- Compare income and expenses month by month
- Break your spending down by category
- Check your top category, your largest expense and how many expenses you've recorded

The categories are Food, Education, Transportation, Shopping, Entertainment, Healthcare and Other.

## Running it

You'll need Python 3.11 or newer.

```bash
git clone https://github.com/Sushanth-14/PocketWise.git
cd PocketWise
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

**macOS and Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address localhost
```

Open the address Streamlit prints, usually `http://localhost:8501`. Head to **Transactions** to add your first entry.

## Good to know

- **Amounts** go in like `1250.50`, without commas. You can use up to two decimal places.
- **Deleting** an entry needs the confirmation box ticked, so you won't lose one by accident.
- **Your data** lives in `pocketwise.sqlite3`, next to the code. It's created the first time you run the app. Back it up if it matters to you.
- **A second database** is handy for demos. Set `POCKETWISE_DB_PATH` to a different file before starting the app.
- **There's no password.** Anyone who can open the app can see and change the records. The `--server.address localhost` part of the run command keeps it to your own computer.
- **Usage statistics:** Streamlit collects some by default. Add `--browser.gatherUsageStats false` to the run command to turn that off.

## How it's put together

| File | What's inside |
|---|---|
| `app.py` | The three pages, the calculations and the charts |
| `database.py` | The database table, input checks, and adding, editing and deleting |
| `requirements.txt` | The Python packages you need |

Money is stored as a whole number of paise rather than as a decimal, so totals don't drift because of rounding. Pandas does the adding up and Plotly draws the charts.

## Ideas for later

- Monthly budgets for each category
- Date and category filters for the transaction history
