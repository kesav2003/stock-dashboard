"""
Main entry point for the Real-Time Stock Market Analytics Dashboard.
Initializes the Dash application and runs the web server.
"""

import os
from dash import Dash

from layouts import build_layout
from callbacks import register_callbacks
from db_manager import DBManager

# Use simulator if YFINANCE fails or for demo without network
USE_SIMULATOR = os.environ.get("USE_SIMULATOR", "false").lower() == "true"

# Seed default watchlist on first run
_db = DBManager()
if not _db.get_watchlist():
    for t in ["AAPL", "MSFT", "GOOGL"]:
        _db.add_to_watchlist(t)

app = Dash(
    __name__,
    title="Real-Time Stock Analytics",
    update_title="Updating...",
    suppress_callback_exceptions=True,
)

app.layout = build_layout()
register_callbacks(app, use_simulator=USE_SIMULATOR)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)
