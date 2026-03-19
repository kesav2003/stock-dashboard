"""
Database manager for SQLite operations.
Handles saving intraday snapshots and retrieving historical data for comparisons.
"""

import sqlite3
from datetime import datetime, date
from contextlib import contextmanager
from typing import Optional
import pandas as pd


class DBManager:
    """Manages SQLite operations with scoped sessions to prevent locking."""

    def __init__(self, db_path: str = "stock_dashboard.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database tables."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS price_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    price REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    date TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS watchlist (
                    ticker TEXT PRIMARY KEY,
                    added_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alert_thresholds (
                    ticker TEXT NOT NULL,
                    threshold_type TEXT NOT NULL,
                    threshold_value REAL NOT NULL,
                    PRIMARY KEY (ticker, threshold_type)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_snapshots_ticker_date 
                ON price_snapshots(ticker, date)
            """)
            conn.commit()

    @contextmanager
    def _get_connection(self):
        """Provide a scoped connection to prevent simultaneous access."""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def save_snapshot(self, ticker: str, price: float, volume: int) -> None:
        """Append a price snapshot for historical tracking."""
        now = datetime.now()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO price_snapshots (ticker, price, volume, timestamp, date) VALUES (?, ?, ?, ?, ?)",
                (ticker, price, volume, now.isoformat(), now.strftime("%Y-%m-%d")),
            )
            conn.commit()

    def get_today_snapshots(self, ticker: str) -> pd.DataFrame:
        """Retrieve today's snapshots for a ticker."""
        today = date.today().strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            df = pd.read_sql_query(
                "SELECT timestamp, price, volume FROM price_snapshots WHERE ticker = ? AND date = ? ORDER BY timestamp",
                conn,
                params=(ticker, today),
            )
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df

    def get_yesterday_snapshots(self, ticker: str) -> pd.DataFrame:
        """Retrieve yesterday's snapshots for historical comparison."""
        from datetime import timedelta
        yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            df = pd.read_sql_query(
                "SELECT timestamp, price, volume FROM price_snapshots WHERE ticker = ? AND date = ? ORDER BY timestamp",
                conn,
                params=(ticker, yesterday),
            )
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df

    def get_watchlist(self) -> list[str]:
        """Retrieve saved watchlist tickers."""
        with self._get_connection() as conn:
            rows = conn.execute("SELECT ticker FROM watchlist ORDER BY added_at").fetchall()
        return [row["ticker"] for row in rows]

    def add_to_watchlist(self, ticker: str) -> None:
        """Add a ticker to the watchlist."""
        ticker = ticker.upper().strip()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO watchlist (ticker, added_at) VALUES (?, ?)",
                (ticker, datetime.now().isoformat()),
            )
            conn.commit()

    def remove_from_watchlist(self, ticker: str) -> None:
        """Remove a ticker from the watchlist."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker.upper(),))
            conn.commit()

    def get_alert_thresholds(self, ticker: str) -> dict:
        """Get alert thresholds for a ticker. Returns {price_above, price_below, pct_above, pct_below}."""
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT threshold_type, threshold_value FROM alert_thresholds WHERE ticker = ?",
                (ticker.upper(),),
            ).fetchall()
        result = {}
        for row in rows:
            result[row["threshold_type"]] = row["threshold_value"]
        return result

    def set_alert_threshold(self, ticker: str, threshold_type: str, value: float) -> None:
        """Set an alert threshold for a ticker."""
        ticker = ticker.upper()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO alert_thresholds (ticker, threshold_type, threshold_value) VALUES (?, ?, ?)",
                (ticker, threshold_type, value),
            )
            conn.commit()
