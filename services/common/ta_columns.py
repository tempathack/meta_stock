"""Canonical column names shared by DDL, ingestion, and consumer.

The ``ta`` library (pinned ``>=0.11,<0.12``) produces a fixed set of indicator
columns when ``add_all_ta_features`` is called on an OHLCV frame. We enumerate
that set here so the Postgres DDL, the upsert SQL, and the Kafka-record→row
splitter cannot drift against each other — bump ``ta``, re-run
``scripts/gen_schema.py``, commit the diff.
"""

from __future__ import annotations

OHLCV_COLUMNS: tuple[str, ...] = (
    "open",
    "high",
    "low",
    "close",
    "adj_close",
    "volume",
)

OHLCV_SOURCE_TO_DB: dict[str, str] = {
    "Open": "open",
    "High": "high",
    "Low": "low",
    "Close": "close",
    "Adj Close": "adj_close",
    "Volume": "volume",
}

_VOLUME_TA: tuple[str, ...] = (
    "volume_adi",
    "volume_obv",
    "volume_cmf",
    "volume_fi",
    "volume_em",
    "volume_sma_em",
    "volume_vpt",
    "volume_vwap",
    "volume_mfi",
    "volume_nvi",
)

_VOLATILITY_TA: tuple[str, ...] = (
    "volatility_bbm",
    "volatility_bbh",
    "volatility_bbl",
    "volatility_bbw",
    "volatility_bbp",
    "volatility_bbhi",
    "volatility_bbli",
    "volatility_kcc",
    "volatility_kch",
    "volatility_kcl",
    "volatility_kcw",
    "volatility_kcp",
    "volatility_kchi",
    "volatility_kcli",
    "volatility_dcl",
    "volatility_dch",
    "volatility_dcm",
    "volatility_dcw",
    "volatility_dcp",
    "volatility_atr",
    "volatility_ui",
)

_TREND_TA: tuple[str, ...] = (
    "trend_macd",
    "trend_macd_signal",
    "trend_macd_diff",
    "trend_sma_fast",
    "trend_sma_slow",
    "trend_ema_fast",
    "trend_ema_slow",
    "trend_vortex_ind_pos",
    "trend_vortex_ind_neg",
    "trend_vortex_ind_diff",
    "trend_trix",
    "trend_mass_index",
    "trend_dpo",
    "trend_kst",
    "trend_kst_sig",
    "trend_kst_diff",
    "trend_ichimoku_conv",
    "trend_ichimoku_base",
    "trend_ichimoku_a",
    "trend_ichimoku_b",
    "trend_stc",
    "trend_adx",
    "trend_adx_pos",
    "trend_adx_neg",
    "trend_cci",
    "trend_visual_ichimoku_a",
    "trend_visual_ichimoku_b",
    "trend_aroon_up",
    "trend_aroon_down",
    "trend_aroon_ind",
    "trend_psar_up",
    "trend_psar_down",
    "trend_psar_up_indicator",
    "trend_psar_down_indicator",
)

_MOMENTUM_TA: tuple[str, ...] = (
    "momentum_rsi",
    "momentum_stoch_rsi",
    "momentum_stoch_rsi_k",
    "momentum_stoch_rsi_d",
    "momentum_tsi",
    "momentum_uo",
    "momentum_stoch",
    "momentum_stoch_signal",
    "momentum_wr",
    "momentum_ao",
    "momentum_roc",
    "momentum_ppo",
    "momentum_ppo_signal",
    "momentum_ppo_hist",
    "momentum_pvo",
    "momentum_pvo_signal",
    "momentum_pvo_hist",
    "momentum_kama",
)

_OTHERS_TA: tuple[str, ...] = (
    "others_dr",
    "others_dlr",
    "others_cr",
)

TA_COLUMNS: tuple[str, ...] = (
    _VOLUME_TA + _VOLATILITY_TA + _TREND_TA + _MOMENTUM_TA + _OTHERS_TA
)

BAR_ROW_COLUMNS: tuple[str, ...] = ("ticker", "ts") + OHLCV_COLUMNS + TA_COLUMNS
