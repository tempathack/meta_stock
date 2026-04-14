"""FRED macroeconomic indicator ingestion (fredapi → Kafka).

Each configured indicator ID (e.g. ``DGS10``, ``UNRATE``, ``CPIAUCSL``) is pulled
as a time series and published as ``{indicator, date, value}`` records, keyed by
indicator.

The API key is defaulted in settings per project direction; override with the
``FRED_API_KEY`` env var in any deployed environment.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
from fredapi import Fred
from pydantic import model_validator
from pydantic_settings import SettingsConfigDict

from services.ingestion.base import BaseIngestion, IngestionConfig
from services.ingestion.daterange import resolve_range


class FredConfig(IngestionConfig):
    source_name: str = "fred"
    kafka_topic: str = "fred-data"

    api_key: str = "2e2cb8e1b34fa198230c9a09ac3bbbf6"
    indicators: list[str]
    lookback_days: int | None = None
    start_date: date | None = None
    end_date: date | None = None

    model_config = SettingsConfigDict(env_prefix="FRED_", extra="ignore")

    @model_validator(mode="after")
    def _validate_range(self) -> "FredConfig":
        resolve_range(
            lookback_days=self.lookback_days,
            start_date=self.start_date,
            end_date=self.end_date,
        )
        return self


class FredHistoricalIngestion(BaseIngestion[list[dict[str, Any]], list[dict[str, Any]]]):
    """Pulls configured FRED series over the resolved date range and publishes
    one record per observation, keyed by indicator."""

    config_cls = FredConfig

    def __init__(self, config: FredConfig | None = None) -> None:
        super().__init__(config)
        self._fred: Fred | None = None

    def setup(self) -> None:
        super().setup()
        self._fred = Fred(api_key=self.config.api_key)  # type: ignore[attr-defined]

    def fetch(self) -> list[dict[str, Any]]:
        if self._fred is None:
            raise RuntimeError("setup() must run before fetch()")
        start, end = resolve_range(
            lookback_days=self.config.lookback_days,  # type: ignore[attr-defined]
            start_date=self.config.start_date,  # type: ignore[attr-defined]
            end_date=self.config.end_date,  # type: ignore[attr-defined]
        )
        records: list[dict[str, Any]] = []
        indicators: list[str] = self.config.indicators  # type: ignore[attr-defined]
        for indicator in indicators:
            series = self._fred.get_series(
                indicator,
                observation_start=start.isoformat(),
                observation_end=end.isoformat(),
            )
            for ts, value in series.items():
                if pd.isna(value):
                    continue
                records.append(
                    {
                        "indicator": indicator,
                        "date": pd.Timestamp(ts).date().isoformat(),
                        "value": float(value),
                    }
                )
        return records

    def ingest(self, payload: list[dict[str, Any]]) -> None:
        count = self.publish(payload, key_field="indicator")
        self.log.info(
            "fred_published",
            extra={
                "count": count,
                "indicators": len(self.config.indicators),  # type: ignore[attr-defined]
            },
        )
