"""Unit tests for the GraphQL API schema.

No DB or Kafka — these tests introspect the schema, exercise resolver logic
with a fake asyncpg pool, and verify the subscription fan-out filters.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest

from services.api.config import APIConfig
from services.api.kafka_bus import KafkaBus
from services.api.schema import schema


# ---------- schema introspection ----------

def test_schema_exposes_all_read_queries():
    sdl = schema.as_str()
    for name in [
        "intradayBars",
        "historicalBars",
        "fredObservations",
        "alerts",
        "latestScores",
        "topReturnZscore",
        "topVolumeSpike",
        "topGap",
        "trainedModels",
        "trainedModel",
        "trainingRuns",
        "predictions",
        "modelPredictionLog",
    ]:
        assert name in sdl, f"missing query field: {name}"


def test_schema_exposes_all_subscriptions():
    sdl = schema.as_str()
    for name in ("intradayBarStream", "alertStream", "scoreStream"):
        assert name in sdl, f"missing subscription field: {name}"


# ---------- resolver unit: query execution with fake pool ----------

@dataclass
class _FakeConn:
    fetch_rows: list[dict[str, Any]] = field(default_factory=list)
    last_sql: str = ""
    last_args: tuple = ()

    async def fetch(self, sql, *args):
        self.last_sql = sql
        self.last_args = args
        return self.fetch_rows

    async def fetchrow(self, sql, *args):
        self.last_sql = sql
        self.last_args = args
        return self.fetch_rows[0] if self.fetch_rows else None

    async def fetchval(self, sql, *args):
        return 1

    async def execute(self, sql):
        return None


class _FakePool:
    def __init__(self, rows):
        self.conn = _FakeConn(fetch_rows=rows)

    def acquire(self):
        pool = self

        class _CM:
            async def __aenter__(self):
                return pool.conn

            async def __aexit__(self, *exc):
                return False

        return _CM()


def _cfg() -> APIConfig:
    return APIConfig(
        postgres_dsn="postgresql://x/x",
        kafka_bootstrap_servers="kafka:9092",
    )  # type: ignore[call-arg]


def test_latest_scores_query_returns_rows():
    rows = [
        {
            "ticker": "AAPL",
            "rule": "return_zscore",
            "ts": datetime(2026, 4, 21, 12, tzinfo=timezone.utc),
            "value": 3.5,
            "abs_value": 3.5,
            "context": '{"close": 192.4}',
            "updated_at": datetime(2026, 4, 21, 12, tzinfo=timezone.utc),
        }
    ]
    pool = _FakePool(rows)
    cfg = _cfg()
    ctx = {"pool": pool, "cfg": cfg, "bus": None}

    result = asyncio.run(
        schema.execute(
            """
            query {
              latestScores(rule: "return_zscore", limit: 5) {
                ticker rule value absValue context
              }
            }
            """,
            context_value=ctx,
        )
    )
    assert result.errors is None, result.errors
    data = result.data["latestScores"][0]
    assert data["ticker"] == "AAPL"
    assert data["rule"] == "return_zscore"
    assert data["value"] == pytest.approx(3.5)
    assert data["absValue"] == pytest.approx(3.5)
    assert data["context"] == {"close": 192.4}


def test_top_gap_query_uses_view():
    rows = [
        {
            "ticker": "NVDA",
            "ts": datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
            "value": -0.06,
            "abs_value": 0.06,
            "context": None,
            "updated_at": datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
        }
    ]
    pool = _FakePool(rows)
    ctx = {"pool": pool, "cfg": _cfg(), "bus": None}

    result = asyncio.run(
        schema.execute(
            "query { topGap(limit: 3) { ticker absValue } }",
            context_value=ctx,
        )
    )
    assert result.errors is None, result.errors
    assert result.data["topGap"][0]["ticker"] == "NVDA"
    assert "v_top_gap" in pool.conn.last_sql


def test_page_limit_is_capped():
    pool = _FakePool([])
    cfg = APIConfig(
        postgres_dsn="postgresql://x/x",
        kafka_bootstrap_servers="kafka:9092",
        max_page_size=10,
    )  # type: ignore[call-arg]
    ctx = {"pool": pool, "cfg": cfg, "bus": None}

    asyncio.run(
        schema.execute(
            "query { alerts(limit: 10000) { ticker } }",
            context_value=ctx,
        )
    )
    # last arg before offset is the LIMIT passed to SQL
    assert pool.conn.last_args[-2] == 10


# ---------- KafkaBus fan-out ----------

def test_kafka_bus_filters_by_predicate():
    async def _scenario():
        cfg = _cfg()
        bus = KafkaBus(cfg=cfg)
        received: list[dict] = []

        async def consumer():
            async for msg in bus.subscribe("intraday-data", lambda m: m.get("ticker") == "AAPL"):
                received.append(msg)
                if len(received) == 2:
                    return

        task = asyncio.create_task(consumer())
        await asyncio.sleep(0)  # let subscribe register

        # simulate inbound messages by directly dispatching to subscribers
        async with bus._lock:
            subs = list(bus._subscribers)
        assert len(subs) == 1
        sub = subs[0]
        for m in [
            {"ticker": "MSFT", "v": 1},
            {"ticker": "AAPL", "v": 2},
            {"ticker": "NVDA", "v": 3},
            {"ticker": "AAPL", "v": 4},
        ]:
            if sub.predicate(m):
                sub.queue.put_nowait(m)

        await asyncio.wait_for(task, timeout=1.0)
        return received

    got = asyncio.run(_scenario())
    assert [m["v"] for m in got] == [2, 4]
