"""Future-shifted target construction for a given price column and horizon.

All generators delegate to :func:`build_target_series` so the math lives in
one place.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_target_series(
    features: pd.DataFrame,
    horizon: int,
    target_kind: str,
    price_column: str,
) -> pd.Series:
    """Return ``y_h`` shifted forward per ticker.

    The input must have a ``(ticker, ts)`` MultiIndex; the shift is applied
    within each ticker group so horizons never cross ticker boundaries.
    """
    if price_column not in features.columns:
        raise KeyError(
            f"price column {price_column!r} not in features (have: "
            f"{list(features.columns)[:5]}… )"
        )
    prices = features[price_column].astype(float)
    grouped = prices.groupby(level="ticker", group_keys=False)
    future = grouped.shift(-horizon)

    if target_kind == "price":
        y = future
    elif target_kind == "log_return":
        y = np.log(future / prices)
    elif target_kind == "pct_return":
        y = (future / prices) - 1.0
    else:
        raise ValueError(f"unknown target_kind: {target_kind!r}")

    y.name = f"target_h{horizon}"
    return y
