"""GraphQL types for alerts, scores, and leaderboard views."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import strawberry

from services.api.schema.scalars import JSON, coerce_jsonb


@strawberry.type
class Alert:
    ticker: str
    ts: datetime
    rule: str
    value: float
    threshold: float
    severity: str
    context: JSON | None  # type: ignore[valid-type]
    created_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "Alert":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            ticker=getter("ticker"),
            ts=getter("ts"),
            rule=getter("rule"),
            value=getter("value"),
            threshold=getter("threshold"),
            severity=getter("severity"),
            context=coerce_jsonb(getter("context")),
            created_at=getter("created_at"),
        )


@strawberry.type
class Score:
    ticker: str
    rule: str
    ts: datetime
    value: float
    abs_value: float
    context: JSON | None  # type: ignore[valid-type]
    updated_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "Score":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            ticker=getter("ticker"),
            rule=getter("rule"),
            ts=getter("ts"),
            value=getter("value"),
            abs_value=getter("abs_value"),
            context=coerce_jsonb(getter("context")),
            updated_at=getter("updated_at"),
        )


@strawberry.type
class LeaderboardRow:
    ticker: str
    ts: datetime
    value: float
    abs_value: float
    context: JSON | None  # type: ignore[valid-type]
    updated_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "LeaderboardRow":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            ticker=getter("ticker"),
            ts=getter("ts"),
            value=getter("value"),
            abs_value=getter("abs_value"),
            context=coerce_jsonb(getter("context")),
            updated_at=getter("updated_at"),
        )
