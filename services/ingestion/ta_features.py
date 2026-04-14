"""Technical-analysis feature mixin for stock ingestions.

Computes the full ``ta`` indicator set (momentum, volume, volatility, trend,
others) on each per-ticker OHLCV DataFrame between fetch and ingest. Mix into
any stock ingestion whose ``transform`` input is ``dict[str, pandas.DataFrame]``
with ``Open``/``High``/``Low``/``Close``/``Volume`` columns.

Chains with :class:`PreprocessingMixin` via cooperative ``super().transform``;
preprocessing steps run first, then TA features are appended to each frame.
"""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd
from ta import add_all_ta_features
from ta.utils import dropna as ta_dropna

_log = logging.getLogger("ingestion.ta")


class TAFeaturesMixin:
    """Append all ``ta`` indicators to each per-ticker DataFrame.

    Class-level attributes control behavior:

    - ``ta_fillna`` (default ``True``) — forward-fill NaN indicators produced by
      warmup windows so the published records don't carry null fields.
    - ``ta_volume_col`` (default ``"Volume"``) — override if the volume column
      has been renamed upstream.
    """

    ta_fillna: bool = True
    ta_volume_col: str = "Volume"

    def transform(self, raw: Any) -> Any:
        data = super().transform(raw)  # type: ignore[misc]

        if not isinstance(data, dict):
            raise TypeError(
                "TAFeaturesMixin expects dict[str, DataFrame]; got "
                f"{type(data).__name__}. Ensure fetch() returns per-ticker frames."
            )

        enriched: dict[str, pd.DataFrame] = {}
        for ticker, df in data.items():
            if df is None or df.empty:
                enriched[ticker] = df
                continue
            clean = ta_dropna(df)
            if clean.empty:
                _log.warning("ta_skip_empty", extra={"ticker": ticker})
                enriched[ticker] = clean
                continue
            with_ta = add_all_ta_features(
                clean,
                open="Open",
                high="High",
                low="Low",
                close="Close",
                volume=self.ta_volume_col,
                fillna=self.ta_fillna,
            )
            enriched[ticker] = with_ta
            _log.debug(
                "ta_features_added",
                extra={"ticker": ticker, "rows": len(with_ta), "cols": with_ta.shape[1]},
            )
        return enriched
