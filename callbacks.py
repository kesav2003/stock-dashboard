"""
Reactive logic for user interactions.
Updates charts, KPI cards, and filters when user interacts or data refreshes.
"""

from dash import Input, Output, State, html
import pandas as pd

from layouts import (
    create_kpi_card,
    create_sentiment_card,
    create_empty_chart,
    create_price_chart,
)
from data_fetcher import DataFetcher
from processor import Processor
from db_manager import DBManager


def register_callbacks(app, use_simulator: bool = False):
    """Register all Dash callbacks."""
    db = DBManager()
    fetcher = DataFetcher(use_simulator=use_simulator)
    processor = Processor(db_manager=db)

    def get_watchlist_tickers():
        tickers = db.get_watchlist()
        if not tickers:
            return ["AAPL", "MSFT", "GOOGL"]  # Default watchlist
        return tickers

    def fetch_and_process():
        tickers = get_watchlist_tickers()
        raw = fetcher.fetch(tickers)
        if not raw:
            return pd.DataFrame(), {}
        df = processor.raw_to_dataframe(raw)
        thresholds = {t: db.get_alert_thresholds(t) for t in tickers}
        df = processor.check_alert_thresholds(df, thresholds)
        df = processor.filter_and_sort(df, "ticker", True)
        sentiment = processor.get_aggregate_sentiment(df)
        for _, row in df.iterrows():
            db.save_snapshot(row["ticker"], row["price"], int(row["volume"]))
        return df, sentiment

    @app.callback(
        Output("add-ticker-btn", "n_clicks"),
        Output("ticker-input", "value"),
        Input("add-ticker-btn", "n_clicks"),
        State("ticker-input", "value"),
        prevent_initial_call=True,
    )
    def add_ticker(n_clicks, value):
        if value and value.strip():
            db.add_to_watchlist(value.strip())
        return 0, ""

    @app.callback(
        Output("stock-data-store", "data"),
        Output("kpi-cards-container", "children"),
        Output("sentiment-container", "children"),
        Output("chart-ticker-dropdown", "options"),
        Output("chart-ticker-dropdown", "value"),
        Input("refresh-interval", "n_intervals"),
        Input("add-ticker-btn", "n_clicks"),
        Input("sort-dropdown", "value"),
        State("chart-ticker-dropdown", "value"),
    )
    def refresh_data(n_intervals, add_clicks, sort_by, current_chart_ticker):
        df, sentiment = fetch_and_process()
        if df.empty:
            return {}, [], html.Div(), [], None
        else:
            ascending = sort_by == "pct_change"  # Gainers = descending pct
            if sort_by == "pct_change":
                df = processor.filter_and_sort(df, "pct_change", False)
            else:
                df = processor.filter_and_sort(df, sort_by, True)
            store_data = df.to_dict("records")
            kpi_children = [
                create_kpi_card(
                    row["ticker"],
                    row["price"],
                    row["pct_change"],
                    int(row["volume"]),
                    row.get("alert_triggered", False),
                )
                for _, row in df.iterrows()
            ]
            sentiment_children = html.Div(
                create_sentiment_card(
                    sentiment["avg_pct_change"],
                    sentiment["gainers"],
                    sentiment["losers"],
                )
            )
            options = [{"label": t, "value": t} for t in df["ticker"].tolist()]
            value = current_chart_ticker if current_chart_ticker in df["ticker"].values else (options[0]["value"] if options else None)
        return store_data, kpi_children, sentiment_children, options, value

    @app.callback(
        Output("price-chart", "figure"),
        Input("chart-ticker-dropdown", "value"),
        Input("stock-data-store", "data"),
        Input("time-window-dropdown", "value"),
    )
    def update_chart(selected_ticker, store_data, window_minutes):
        if not selected_ticker or not store_data:
            return create_empty_chart()
        df = pd.DataFrame(store_data)
        ticker_row = df[df["ticker"] == selected_ticker]
        if ticker_row.empty:
            return create_empty_chart()
        today_df, yesterday_df = processor.get_chart_data(selected_ticker, window_minutes or 60, db)
        return create_price_chart(today_df, selected_ticker, yesterday_df)
