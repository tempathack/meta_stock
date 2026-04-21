"""GraphQL types for market data: bars + FRED observations."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import strawberry

from services.api.schema.scalars import JSON
from services.common.ta_columns import OHLCV_COLUMNS, TA_COLUMNS


def _ta_map(row: Any, names: list[str] | None = None) -> dict[str, float | None]:
    cols = names or list(TA_COLUMNS)
    out: dict[str, float | None] = {}
    for c in cols:
        if c not in TA_COLUMNS:
            continue
        out[c] = row.get(c) if isinstance(row, dict) else row[c]
    return out


@strawberry.type
class IntradayBar:
    ticker: str
    ts: datetime
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    adj_close: float | None
    volume: float | None
    ta: JSON  # type: ignore[valid-type]

    @strawberry.field
    def ta_columns(self, names: list[str] | None = None) -> JSON:  # type: ignore[valid-type]
        return _ta_map(self._row, names)

    _row: strawberry.Private[Any]

    @classmethod
    def from_row(cls, row: Any) -> "IntradayBar":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            ticker=getter("ticker"),
            ts=getter("ts"),
            open=getter("open"),
            high=getter("high"),
            low=getter("low"),
            close=getter("close"),
            adj_close=getter("adj_close"),
            volume=getter("volume"),
            ta={c: getter(c) for c in TA_COLUMNS},
            _row=row,
        )


@strawberry.type
class HistoricalBar:
    ticker: str
    ts: datetime
    open: float | None
    high: float | None
    low: float | None
    close: float | None
    adj_close: float | None
    volume: float | None
    ta: JSON  # type: ignore[valid-type]

    @strawberry.field
    def ta_columns(self, names: list[str] | None = None) -> JSON:  # type: ignore[valid-type]
        return _ta_map(self._row, names)

    _row: strawberry.Private[Any]

    @classmethod
    def from_row(cls, row: Any) -> "HistoricalBar":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            ticker=getter("ticker"),
            ts=getter("ts"),
            open=getter("open"),
            high=getter("high"),
            low=getter("low"),
            close=getter("close"),
            adj_close=getter("adj_close"),
            volume=getter("volume"),
            ta={c: getter(c) for c in TA_COLUMNS},
            _row=row,
        )


@strawberry.type
class FredObservation:
    indicator: str
    obs_date: date
    value: float | None
    ingested_at: datetime | None = None

    @classmethod
    def from_row(cls, row: Any) -> "FredObservation":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            indicator=getter("indicator"),
            obs_date=getter("obs_date"),
            value=getter("value"),
            ingested_at=getter("ingested_at"),
        )


# Expose constant lists so introspection tooling can enumerate them.
OHLCV_FIELDS = list(OHLCV_COLUMNS)
TA_FIELDS = list(TA_COLUMNS)
