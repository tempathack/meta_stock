"""Historical price ingestion (yfinance → TA features → Kafka).

Accepts either a ``lookback_days`` window or an explicit ``start_date`` /
``end_date`` pair — validated at config-load time via ``resolve_range``.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import yfinance as yf
from pydantic import model_validator
from pydantic_settings import SettingsConfigDict

from services.common.tickers import SP500_TICKERS
from services.ingestion.base import BaseIngestion, IngestionConfig
from services.ingestion.daterange import resolve_range
from services.ingestion.preprocessing import PreprocessingMixin
from services.ingestion.ta_features import TAFeaturesMixin
from services.ingestion.yf_common import frames_to_records, yfinance_to_frames


class HistoricalConfig(IngestionConfig):
    source_name: str = "historical"
    kafka_topic: str = "historical-data"

    # Defaults to the canonical S&P 500 list from services.common.tickers.
    # Override via HISTORICAL_TICKERS env var for ad-hoc subsets.
    tickers: list[str] = list(SP500_TICKERS)
    lookback_days: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    interval: str = "1d"

    model_config = SettingsConfigDict(env_prefix="HISTORICAL_", extra="ignore")

    @model_validator(mode="after")
    def _validate_range(self) -> "HistoricalConfig":
        resolve_range(
            lookback_days=self.lookback_days,
            start_date=self.start_date,
            end_date=self.end_date,
        )
        return self


class HistoricalIngestion(
    TAFeaturesMixin,
    PreprocessingMixin,
    BaseIngestion[dict[str, pd.DataFrame], dict[str, pd.DataFrame]],
):
    """Historical OHLCV bars per ticker, enriched with the full ``ta`` indicator
    set, published as JSON records keyed by ticker."""

    config_cls = HistoricalConfig

    def fetch(self) -> dict[str, pd.DataFrame]:
        start, end = resolve_range(
            lookback_days=self.config.lookback_days,  # type: ignore[attr-defined]
            start_date=self.config.start_date,  # type: ignore[attr-defined]
            end_date=self.config.end_date,  # type: ignore[attr-defined]
        )
        df = yf.download(
            tickers=self.config.tickers,  # type: ignore[attr-defined]
            start=start.isoformat(),
            end=end.isoformat(),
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
            "historical_published",
            extra={"count": count, "tickers": len(payload)},
        )
