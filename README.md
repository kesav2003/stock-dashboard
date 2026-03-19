# Real-Time Stock Market Analytics Dashboard

A web-based dashboard for retail investors to monitor live stock prices, KPIs, and market sentiment.

## Setup

1. Create and activate the virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the dashboard:

```bash
python app.py
```

4. Open http://localhost:8050 in your browser.

## Features

- **Live Watchlist** – Add tickers (AAPL, TSLA, etc.) and monitor prices
- **KPI Cards** – Current price, % change, volume per ticker
- **Market Sentiment** – Aggregate gainers vs losers
- **Real-Time Charts** – Price charts with 5min, 30min, 1hr, full-day views
- **Historical Comparison** – Today vs yesterday (after data accumulates)

## Simulator Mode

To run without network (simulated data):

```bash
USE_SIMULATOR=true python app.py
```
