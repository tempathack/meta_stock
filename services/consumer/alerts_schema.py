"""Kafka-record → DB-row converters for alerts and scores topics.

The Flink producer emits canonical JSON (see services/flink_alerts/detector.py).
This module shapes those messages into tuples matching the `alerts` and
`latest_scores` table columns. ``context`` is JSON-encoded back to a string
so psycopg can cast to JSONB via the ``%s::jsonb`` placeholder.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any


def _parse_ts(raw: Any) -> datetime:
    dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def split_alert(record: dict[str, Any]) -> tuple:
    """Row order must match services.alerts.schema.ALERT_COLUMNS."""
    return (
        record["ticker"],
        _parse_ts(record["ts"]),
        record["rule"],
        float(record["value"]),
        float(record["threshold"]),
        record["severity"],
        json.dumps(record.get("context") or {}),
    )


def split_score(record: dict[str, Any]) -> tuple:
    """Row order must match services.alerts.schema.LATEST_SCORE_COLUMNS."""
    return (
        record["ticker"],
        record["rule"],
        _parse_ts(record["ts"]),
        float(record["value"]),
        float(record["abs_value"]),
        json.dumps(record.get("context") or {}),
    )
