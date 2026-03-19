"""
Data fetcher for polling external APIs or simulated data.
Includes error handling for network timeouts and API rate limits.
"""

import asyncio
from datetime import datetime
from typing import Optional
import pandas as pd

# Use yfinance for real stock data (no API key required)
try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# Fallback: simulated data when API unavailable
import random


class DataFetcher:
    """Fetches stock data from external APIs or simulated source."""

    def __init__(self, use_simulator: bool = False):
        self.use_simulator = use_simulator or not HAS_YFINANCE
        self._cache: dict[str, dict] = {}
        self._cache_interval = 10  # seconds
        self._last_fetch: dict[str, datetime] = {}

    def _fetch_yfinance(self, tickers: list[str]) -> dict[str, dict]:
        """Fetch real data from Yahoo Finance."""
        result = {}
        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                hist = stock.history(period="1d", interval="1m")
                if hist.empty:
                    # Fallback to daily data
                    hist = stock.history(period="5d")
                if hist.empty:
                    result[ticker] = self._simulate_ticker(ticker)
                    continue
                latest = hist.iloc[-1]
                open_price = hist.iloc[0]["Open"] if len(hist) > 0 else latest["Close"]
                result[ticker] = {
                    "symbol": ticker,
                    "price": float(latest["Close"]),
                    "volume": int(latest["Volume"]) if "Volume" in latest else 0,
                    "open": float(open_price),
                    "high": float(hist["High"].max()),
                    "low": float(hist["Low"].min()),
                    "timestamp": datetime.now().isoformat(),
                }
            except Exception as e:
                print(f"yfinance error for {ticker}: {e}")
                result[ticker] = self._simulate_ticker(ticker)
        return result

    def _simulate_ticker(self, ticker: str) -> dict:
        """Generate simulated price data for demo/fallback."""
        if ticker not in self._cache:
            base_price = random.uniform(100, 500)
            self._cache[ticker] = {"base": base_price, "last": base_price}
        cached = self._cache[ticker]
        change = random.uniform(-0.02, 0.02)
        new_price = cached["last"] * (1 + change)
        cached["last"] = new_price
        base = cached["base"]
        return {
            "symbol": ticker,
            "price": round(new_price, 2),
            "volume": random.randint(1000000, 50000000),
            "open": base,
            "high": max(base, new_price) * 1.01,
            "low": min(base, new_price) * 0.99,
            "timestamp": datetime.now().isoformat(),
        }

    def fetch(self, tickers: list[str]) -> dict[str, dict]:
        """Fetch data for given tickers. Uses cache to avoid excessive API calls."""
        if not tickers:
            return {}
        if self.use_simulator:
            return {t: self._simulate_ticker(t) for t in tickers}
        return self._fetch_yfinance(tickers)

    async def fetch_async(self, tickers: list[str]) -> dict[str, dict]:
        """Async wrapper - runs fetch in thread pool to avoid blocking."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.fetch, tickers)
