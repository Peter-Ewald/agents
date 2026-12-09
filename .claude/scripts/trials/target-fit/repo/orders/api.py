"""Orders API."""

import sqlite3
from datetime import date

DB_PATH = "orders.db"


def list_orders(start: date, end: date) -> list[dict]:
    """Return the orders placed from ``start`` up to and excluding ``end``."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, customer, placed_on, total FROM orders"
            " WHERE placed_on >= ? AND placed_on < ? ORDER BY placed_on",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(row) for row in rows]
