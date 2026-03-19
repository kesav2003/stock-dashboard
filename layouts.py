"""
Layout definitions for the dashboard.
Defines CSS grid, KPI card templates, and graph containers.
"""

import dash
from dash import dcc, html
import plotly.graph_objects as go


def create_kpi_card(ticker: str, price: float, pct_change: float, volume: int, alert: bool = False) -> html.Div:
    """Create a compact KPI card for a ticker."""
    color = "#22c55e" if pct_change >= 0 else "#ef4444"
    border_color = "#f59e0b" if alert else "#e5e7eb"
    return html.Div(
        [
            html.Div(ticker, className="kpi-ticker", style={"fontWeight": "bold"}),
            html.Div(f"${price:,.2f}", className="kpi-price"),
            html.Div(
                f"{pct_change:+.2f}%" if pct_change != 0 else "0.00%",
                style={"color": color, "fontSize": "0.9em"},
            ),
            html.Div(f"Vol: {volume:,}", className="kpi-volume", style={"fontSize": "0.75em", "color": "#6b7280"}),
        ],
        className="kpi-card",
        style={
            "borderLeft": f"4px solid {border_color}" if alert else "4px solid #e5e7eb",
        },
    )


def create_sentiment_card(avg_pct: float, gainers: int, losers: int) -> html.Div:
    """Create aggregate market sentiment overview card."""
    color = "#22c55e" if avg_pct >= 0 else "#ef4444"
    return html.Div(
        [
            html.Div("Market Sentiment", style={"fontWeight": "bold", "marginBottom": "8px"}),
            html.Div(f"Avg Change: {avg_pct:+.2f}%", style={"color": color}),
            html.Div(f"Gainers: {gainers} | Losers: {losers}", style={"fontSize": "0.9em", "marginTop": "4px"}),
        ],
        className="sentiment-card",
    )


def create_empty_chart() -> go.Figure:
    """Create placeholder empty chart."""
    fig = go.Figure()
    fig.add_annotation(
        text="Select a ticker and wait for data",
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 16},
    )
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=40, r=40, t=40, b=40),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=300,
    )
    return fig


def create_price_chart(df, ticker: str, yesterday_df=None) -> go.Figure:
    """Create line chart for price over time."""
    fig = go.Figure()
    if df is not None and not df.empty and "timestamp" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df["price"],
                mode="lines+markers",
                name=f"{ticker} Today",
                line=dict(color="#3b82f6", width=2),
            )
        )
    if yesterday_df is not None and not yesterday_df.empty:
        fig.add_trace(
            go.Scatter(
                x=yesterday_df["timestamp"],
                y=yesterday_df["price"],
                mode="lines",
                name=f"{ticker} Yesterday",
                line=dict(color="#9ca3af", width=1, dash="dash"),
            )
        )
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=50, r=30, t=30, b=50),
        xaxis_title="Time",
        yaxis_title="Price ($)",
        height=300,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def build_layout() -> html.Div:
    """Build the main dashboard layout."""
    return html.Div(
        [
            html.Link(
                href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Outfit:wght@400;600;700&display=swap",
                rel="stylesheet",
            ),
            html.Div(
                [
                    html.H1(
                        "Real-Time Stock Analytics",
                        style={
                            "fontFamily": "'Outfit', sans-serif",
                            "fontWeight": 700,
                            "color": "#0f172a",
                            "margin": 0,
                        },
                    ),
                    html.P(
                        "Live watchlist monitoring for retail investors",
                        style={"color": "#64748b", "marginTop": "4px", "fontSize": "0.95em"},
                    ),
                ],
                className="header",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Add Ticker", style={"fontSize": "0.85em", "fontWeight": 600}),
                            dcc.Input(
                                id="ticker-input",
                                type="text",
                                placeholder="e.g. AAPL, TSLA",
                                debounce=True,
                                style={
                                    "width": "100%",
                                    "padding": "8px 12px",
                                    "border": "1px solid #e2e8f0",
                                    "borderRadius": "6px",
                                    "fontFamily": "'JetBrains Mono', monospace",
                                },
                            ),
                            html.Button(
                                "Add",
                                id="add-ticker-btn",
                                n_clicks=0,
                                style={
                                    "marginTop": "8px",
                                    "padding": "8px 16px",
                                    "background": "#3b82f6",
                                    "color": "white",
                                    "border": "none",
                                    "borderRadius": "6px",
                                    "cursor": "pointer",
                                    "fontWeight": 600,
                                },
                            ),
                        ],
                        className="watchlist-controls",
                    ),
                    html.Div(
                        [
                            html.Label("Sort By", style={"fontSize": "0.85em", "fontWeight": 600}),
                            dcc.Dropdown(
                                id="sort-dropdown",
                                options=[
                                    {"label": "Ticker", "value": "ticker"},
                                    {"label": "Volume (High→Low)", "value": "volume"},
                                    {"label": "% Change (Gainers)", "value": "pct_change"},
                                    {"label": "Volatility", "value": "volatility"},
                                ],
                                value="ticker",
                                clearable=False,
                            ),
                        ],
                        className="sort-controls",
                    ),
                    html.Div(
                        [
                            html.Label("Time Window", style={"fontSize": "0.85em", "fontWeight": 600}),
                            dcc.Dropdown(
                                id="time-window-dropdown",
                                options=[
                                    {"label": "5 min", "value": 5},
                                    {"label": "30 min", "value": 30},
                                    {"label": "1 hour", "value": 60},
                                    {"label": "Full day", "value": 480},
                                ],
                                value=60,
                                clearable=False,
                            ),
                        ],
                        className="time-controls",
                    ),
                ],
                className="controls-row",
            ),
            html.Div(id="sentiment-container", className="sentiment-container"),
            html.Div(id="kpi-cards-container", className="kpi-cards-grid"),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Select Ticker for Chart", style={"fontSize": "0.85em", "fontWeight": 600}),
                            dcc.Dropdown(id="chart-ticker-dropdown", options=[], value=None, clearable=False),
                        ],
                        style={"marginBottom": "12px"},
                    ),
                    dcc.Graph(id="price-chart", figure=create_empty_chart(), config={"displayModeBar": True}),
                ],
                className="chart-container",
            ),
            dcc.Interval(id="refresh-interval", interval=30_000, n_intervals=0),
            dcc.Store(id="stock-data-store", data={}),
        ],
        className="dashboard",
        style={
            "fontFamily": "'Outfit', sans-serif",
            "maxWidth": "1400px",
            "margin": "0 auto",
            "padding": "24px",
            "background": "#f8fafc",
        },
    )


