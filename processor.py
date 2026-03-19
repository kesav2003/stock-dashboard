"""
Data processor for real-time analytics.
Uses Pandas for moving averages, percentage changes, and alert threshold checks.
"""

import pandas as pd
import numpy as np
from typing import Optional
from datetime import datetime, timedelta


class Processor:
    """Processes stock data and computes analytics."""

    def __init__(self, db_manager=None):
        self.db_manager = db_manager

    def raw_to_dataframe(self, raw_data: dict[str, dict]) -> pd.DataFrame:
        """Convert raw API response to DataFrame with computed columns."""
        if not raw_data:
            return pd.DataFrame()
        rows = []
        for ticker, data in raw_data.items():
            price = data.get("price", 0)
            open_price = data.get("open", price)
            pct_change = ((price - open_price) / open_price * 100) if open_price else 0
            rows.append({
                "ticker": ticker,
                "price": price,
                "volume": data.get("volume", 0),
                "open": open_price,
                "high": data.get("high", price),
                "low": data.get("low", price),
                "pct_change": round(pct_change, 2),
                "abs_change": round(price - open_price, 2),
                "timestamp": data.get("timestamp", datetime.now().isoformat()),
            })
        df = pd.DataFrame(rows)
        return df

    def add_moving_average(self, df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
        """Add simple moving average column (for time-series data)."""
        if df.empty or "price" not in df.columns:
            return df
        df = df.copy()
        df["ma"] = df["price"].rolling(window=min(window, len(df)), min_periods=1).mean()
        return df

    def check_alert_thresholds(self, df: pd.DataFrame, thresholds: dict[str, dict]) -> pd.DataFrame:
        """Check values against user-defined alert thresholds. Adds 'alert_triggered' column."""
        if df.empty:
            return df
        df = df.copy()
        alerts = []
        for _, row in df.iterrows():
            ticker = row["ticker"]
            thresh = thresholds.get(ticker.upper(), {})
            triggered = False
            price = row.get("price", 0)
            pct = row.get("pct_change", 0)
            if thresh.get("price_above") and price >= thresh["price_above"]:
                triggered = True
            if thresh.get("price_below") and price <= thresh["price_below"]:
                triggered = True
            if thresh.get("pct_above") and pct >= thresh["pct_above"]:
                triggered = True
            if thresh.get("pct_below") and pct <= thresh["pct_below"]:
                triggered = True
            alerts.append(triggered)
        df["alert_triggered"] = alerts
        return df

    def get_aggregate_sentiment(self, df: pd.DataFrame) -> dict:
        """Compute big-picture metrics: avg % change, gainers vs losers ratio."""
        if df.empty:
            return {"avg_pct_change": 0, "gainers": 0, "losers": 0, "gainers_ratio": 0.5}
        gainers = (df["pct_change"] > 0).sum()
        losers = (df["pct_change"] < 0).sum()
        total = len(df)
        return {
            "avg_pct_change": round(df["pct_change"].mean(), 2),
            "gainers": int(gainers),
            "losers": int(losers),
            "gainers_ratio": round(gainers / total, 2) if total > 0 else 0.5,
        }

    def filter_and_sort(
        self,
        df: pd.DataFrame,
        sort_by: str = "ticker",
        ascending: bool = True,
    ) -> pd.DataFrame:
        """Filter and sort watchlist by volume, pct_change, or volatility."""
        if df.empty:
            return df
        df = df.copy()
        if sort_by == "volume":
            df = df.sort_values("volume", ascending=ascending)
        elif sort_by == "pct_change":
            df = df.sort_values("pct_change", ascending=ascending)
        elif sort_by == "volatility":
            df["volatility"] = (df["high"] - df["low"]) / df["low"] * 100
            df = df.sort_values("volatility", ascending=ascending)
        else:
            df = df.sort_values("ticker", ascending=ascending)
        return df.reset_index(drop=True)

    def get_chart_data(
        self,
        ticker: str,
        window_minutes: int = 60,
        db_manager=None,
    ) -> tuple[pd.DataFrame, Optional[pd.DataFrame]]:
        """Get time-series data for charts: today's data and optionally yesterday's."""
        db = db_manager or self.db_manager
        if not db:
            return pd.DataFrame(), None
        today_df = db.get_today_snapshots(ticker)
        yesterday_df = db.get_yesterday_snapshots(ticker)
        if not today_df.empty:
            cutoff = datetime.now() - timedelta(minutes=window_minutes)
            today_df = today_df[today_df["timestamp"] >= cutoff]
        return today_df, yesterday_df if not yesterday_df.empty else None
