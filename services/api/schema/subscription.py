"""Root GraphQL Subscription — live fan-out from Kafka.

Each resolver resolves to an async generator. The ``KafkaBus`` in the request
context owns the single shared consumer; this module only decodes messages
into typed objects and applies per-subscriber filters.

Subscription messages reuse the shapes parsed by the existing
:mod:`services.consumer` modules (``alerts_schema`` for alerts/scores and
``schema_split`` semantics for bars), so the live frames match what's
ultimately written to Postgres.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, AsyncGenerator

import strawberry
from strawberry.types import Info

from services.api.kafka_bus import KafkaBus
from services.api.schema.scalars import coerce_jsonb
from services.api.schema.types_alerts import Alert, Score
from services.api.schema.types_market import IntradayBar
from services.common.ta_columns import OHLCV_SOURCE_TO_DB, TA_COLUMNS


def _parse_ts(raw: Any) -> datetime:
    dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _bar_from_msg(msg: dict[str, Any]) -> IntradayBar:
    # Flink/ingestion emits the yfinance-style payload: Open/High/Low/Close/Adj Close/Volume
    # plus TA columns. We remap OHLCV to DB casing to stay consistent with Postgres queries.
    remapped: dict[str, Any] = {"ticker": msg["ticker"], "ts": _parse_ts(msg["Datetime"])}
    for src, dst in OHLCV_SOURCE_TO_DB.items():
        remapped[dst] = msg.get(src)
    for c in TA_COLUMNS:
        remapped[c] = msg.get(c)
    return IntradayBar.from_row(remapped)


def _alert_from_msg(msg: dict[str, Any]) -> Alert:
    return Alert(
        ticker=msg["ticker"],
        ts=_parse_ts(msg["ts"]),
        rule=msg["rule"],
        value=float(msg["value"]),
        threshold=float(msg["threshold"]),
        severity=msg["severity"],
        context=coerce_jsonb(msg.get("context")),
        created_at=_parse_ts(msg.get("created_at") or msg["ts"]),
    )


def _score_from_msg(msg: dict[str, Any]) -> Score:
    ts = _parse_ts(msg["ts"])
    return Score(
        ticker=msg["ticker"],
        rule=msg["rule"],
        ts=ts,
        value=float(msg["value"]),
        abs_value=float(msg["abs_value"]),
        context=coerce_jsonb(msg.get("context")),
        updated_at=ts,
    )


def _match(values: list[str] | None, key: str):
    wanted = set(values) if values else None

    def predicate(msg: dict[str, Any]) -> bool:
        if wanted is None:
            return True
        return msg.get(key) in wanted

    return predicate


def _match_all(*predicates):
    def combined(msg: dict[str, Any]) -> bool:
        return all(p(msg) for p in predicates)

    return combined


@strawberry.type
class Subscription:
    @strawberry.subscription
    async def intraday_bar_stream(
        self, info: Info, tickers: list[str] | None = None
    ) -> AsyncGenerator[IntradayBar, None]:
        bus: KafkaBus = info.context["bus"]
        topic = info.context["cfg"].intraday_topic
        async for msg in bus.subscribe(topic, _match(tickers, "ticker")):
            yield _bar_from_msg(msg)

    @strawberry.subscription
    async def alert_stream(
        self,
        info: Info,
        tickers: list[str] | None = None,
        rules: list[str] | None = None,
        severity: str | None = None,
    ) -> AsyncGenerator[Alert, None]:
        bus: KafkaBus = info.context["bus"]
        topic = info.context["cfg"].alerts_topic
        preds = [_match(tickers, "ticker"), _match(rules, "rule")]
        if severity:
            preds.append(_match([severity], "severity"))
        async for msg in bus.subscribe(topic, _match_all(*preds)):
            yield _alert_from_msg(msg)

    @strawberry.subscription
    async def score_stream(
        self,
        info: Info,
        tickers: list[str] | None = None,
        rules: list[str] | None = None,
    ) -> AsyncGenerator[Score, None]:
        bus: KafkaBus = info.context["bus"]
        topic = info.context["cfg"].scores_topic
        preds = [_match(tickers, "ticker"), _match(rules, "rule")]
        async for msg in bus.subscribe(topic, _match_all(*preds)):
            yield _score_from_msg(msg)
