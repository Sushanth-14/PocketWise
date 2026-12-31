"""SQLite storage and validation for PocketWise."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

CATEGORIES = (
    "Food", "Education", "Transportation", "Shopping", "Entertainment",
    "Healthcare", "Other",
)
KINDS = ("Income", "Expense")
DB_PATH = Path(os.getenv("POCKETWISE_DB_PATH", Path(__file__).with_name("pocketwise.sqlite3")))


@contextmanager
def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize():
    with connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL CHECK (kind IN ('Income', 'Expense')),
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)


def list_transactions():
    with connect() as connection:
        rows = connection.execute(
            "SELECT * FROM transactions ORDER BY date DESC, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def save_transaction(kind, amount, day, category, description, transaction_id=None):
    # Convert to integer cents before storing to keep totals exact.
    try:
        value = Decimal(amount.strip())
    except InvalidOperation:
        raise ValueError("Enter a valid amount, such as 12.50.") from None
    if not value.is_finite() or not Decimal("0.01") <= value <= Decimal("999999999.99"):
        raise ValueError("Enter an amount between 0.01 and 999,999,999.99.")
    cents = int(value * 100)
    if Decimal(cents) / 100 != value:
        raise ValueError("Use at most two decimal places.")
    if kind not in KINDS or category not in CATEGORIES or type(day) is not date:
        raise ValueError("Choose a valid type, category, and date.")
    description = description.strip()
    if len(description) > 200:
        raise ValueError("Keep the description to 200 characters or fewer.")
    values = (kind, cents, day.isoformat(), category, description)
    with connect() as connection:
        if transaction_id is None:
            connection.execute("""
                INSERT INTO transactions (kind, amount_cents, date, category, description)
                VALUES (?, ?, ?, ?, ?)
            """, values)
        else:
            result = connection.execute("""
                UPDATE transactions
                SET kind = ?, amount_cents = ?, date = ?, category = ?, description = ?
                WHERE id = ?
            """, (*values, transaction_id))
            if result.rowcount == 0:
                raise ValueError("This transaction has already been removed.")


def delete_transaction(transaction_id):
    with connect() as connection:
        connection.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
