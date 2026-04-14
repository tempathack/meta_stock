"""Shared helpers for yfinance-backed ingestions.

Stock ingestions work on a canonical ``dict[ticker, DataFrame]`` shape through the
preprocessing + TA pipeline so indicators can be computed per ticker, then get
flattened to JSON records at ingest time.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

OHLCV_COLUMNS = ("Open", "High", "Low", "Close", "Adj Close", "Volume")


def yfinance_to_frames(
    df: pd.DataFrame,
    tickers: list[str],
) -> dict[str, pd.DataFrame]:
    """Split a yfinance download into one DataFrame per ticker.

    Handles both the multi-ticker (``MultiIndex`` columns) and single-ticker
    (flat columns) shapes. Empty per-ticker frames are dropped.
    """
    if df is None or df.empty:
        return {}

    frames: dict[str, pd.DataFrame] = {}

    if isinstance(df.columns, pd.MultiIndex):
        for ticker in df.columns.get_level_values(0).unique():
            sub = df[ticker].dropna(how="all")
            if not sub.empty:
                frames[ticker] = sub
    else:
        if not tickers:
            raise ValueError("tickers must be provided for flat-column frames")
        sub = df.dropna(how="all")
        if not sub.empty:
            frames[tickers[0]] = sub

    return frames


def frames_to_records(frames: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """Flatten ``{ticker: df}`` into a list of JSON-ready dicts.

    Each record carries a ``ticker`` field plus the reset-index timestamp column
    and all remaining DataFrame columns (OHLCV + any TA features that were
    added upstream).
    """
    records: list[dict[str, Any]] = []
    for ticker, df in frames.items():
        if df.empty:
            continue
        flat = df.reset_index()
        flat["ticker"] = ticker
        records.extend(flat.to_dict(orient="records"))
    return records
