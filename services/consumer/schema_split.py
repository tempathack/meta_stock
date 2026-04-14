"""Kafka-record → DB-row converter.

The ingestion side publishes pandas-flavored dicts (``Open``/``High``/…,
``Datetime``/``Date``, plus ~86 ``ta`` columns). This module maps those records
into the canonical DB row shape defined in ``services.common.ta_columns``,
sanitizing NaN/None for the typed columns.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timezone
from typing import Any

from services.common.ta_columns import OHLCV_SOURCE_TO_DB, TA_COLUMNS


def _clean_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, str):
        s = value.strip()
        if s == "" or s.lower() == "nan":
            return None
        try:
            value = float(s)
        except ValueError:
            return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _clean_int(value: Any) -> int | None:
    f = _clean_float(value)
    if f is None:
        return None
    return int(f)


def _parse_intraday_ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value)
        dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _parse_historical_ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        dt = value
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    s = str(value)
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        d = date.fromisoformat(s[:10])
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def split_bar(record: dict[str, Any], ts_field: str) -> tuple:
    """Return a fixed-order tuple matching ``BAR_ROW_COLUMNS``:
    ``(ticker, ts, *OHLCV, *TA_COLUMNS)``.
    """
    ticker = record["ticker"]
    raw_ts = record[ts_field]
    ts = _parse_intraday_ts(raw_ts) if ts_field == "Datetime" else _parse_historical_ts(raw_ts)

    row: list[Any] = [ticker, ts]
    for src, db_col in OHLCV_SOURCE_TO_DB.items():
        raw = record.get(src)
        if db_col == "volume":
            row.append(_clean_int(raw))
        else:
            row.append(_clean_float(raw))
    for col in TA_COLUMNS:
        row.append(_clean_float(record.get(col)))
    return tuple(row)


def split_fred(record: dict[str, Any]) -> tuple[str, date, float | None]:
    indicator = record["indicator"]
    obs_date = date.fromisoformat(str(record["date"])[:10])
    return indicator, obs_date, _clean_float(record.get("value"))
