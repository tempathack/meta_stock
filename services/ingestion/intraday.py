"""Intraday price ingestion (yfinance → TA features → Kafka)."""

from __future__ import annotations

from typing import Any

import pandas as pd
import yfinance as yf
from pydantic_settings import SettingsConfigDict

from services.ingestion.base import BaseIngestion, IngestionConfig
from services.common.tickers import SP500_TICKERS
from services.ingestion.preprocessing import PreprocessingMixin
from services.ingestion.ta_features import TAFeaturesMixin
from services.ingestion.yf_common import frames_to_records, yfinance_to_frames


class IntradayConfig(IngestionConfig):
    source_name: str = "intraday"
    kafka_topic: str = "intraday-data"

    # Defaults to the canonical S&P 500 list from services.common.tickers.
    # Override via INTRADAY_TICKERS env var for ad-hoc subsets.
    tickers: list[str] = list(SP500_TICKERS)
    period: str = "1d"
    interval: str = "1m"

    model_config = SettingsConfigDict(env_prefix="INTRADAY_", extra="ignore")


class IntradayIngestion(
    TAFeaturesMixin,
    PreprocessingMixin,
    BaseIngestion[dict[str, pd.DataFrame], dict[str, pd.DataFrame]],
):
    """Intraday OHLCV bars per ticker, enriched with the full ``ta`` indicator
    set, published as JSON records keyed by ticker."""

    config_cls = IntradayConfig

    def fetch(self) -> dict[str, pd.DataFrame]:
        df = yf.download(
            tickers=self.config.tickers,  # type: ignore[attr-defined]
            period=self.config.period,  # type: ignore[attr-defined]
            interval=self.config.interval,  # type: ignore[attr-defined]
            group_by="ticker",
            auto_adjust=False,
            progress=False,
            threads=True,
        )
        return yfinance_to_frames(df, self.config.tickers)  # type: ignore[attr-defined]

    def ingest(self, payload: dict[str, pd.DataFrame]) -> None:
        records = frames_to_records(payload)
        count = self.publish(records, key_field="ticker")
        self.log.info(
            "intraday_published",
            extra={"count": count, "tickers": len(payload)},
        )
