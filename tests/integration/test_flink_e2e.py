"""End-to-end test: publish synthetic intraday bars and verify DB state.

Assumes the full docker-compose stack is running (postgres + kafka + flink
+ alerts-consumer + scores-consumer + flink-alerts-job already submitted).
Run with:
    docker compose -f docker/docker-compose.yml up -d
    pytest tests/integration/test_flink_e2e.py -v

Cleans up by DELETE-ing the test ticker's rows at the end.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timedelta, timezone

import psycopg
import pytest
from confluent_kafka import Producer

KAFKA_BOOTSTRAP = os.getenv("TEST_KAFKA_BOOTSTRAP", "localhost:29099")
POSTGRES_DSN = os.getenv("TEST_POSTGRES_DSN", "postgresql://stock:stock@localhost:5439/stock")
TEST_TICKER = "__TEST_ETF__"
TOPIC = "intraday-data"


def _bar(ts: datetime, close: float, volume: float, open_price: float | None = None) -> dict:
    return {
        "ticker": TEST_TICKER,
        "Datetime": ts.isoformat(),
        "Open": open_price if open_price is not None else close,
        "High": close,
        "Low": close,
        "Close": close,
        "Adj Close": close,
        "Volume": volume,
    }


@pytest.fixture(scope="module")
def cleanup():
    yield
    with psycopg.connect(POSTGRES_DSN) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM alerts WHERE ticker = %s", (TEST_TICKER,))
            cur.execute("DELETE FROM latest_scores WHERE ticker = %s", (TEST_TICKER,))
        conn.commit()


def test_e2e_synthetic_feed_populates_scores_and_alerts(cleanup):
    producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP})
    start = datetime(2026, 4, 14, 13, 30, tzinfo=timezone.utc)  # day 1

    # 40 stable bars to warm the window (min_window_n=20)
    for i in range(40):
        ts = start + timedelta(minutes=i)
        b = _bar(ts=ts, close=100.0 + 0.01 * (i % 2), volume=1_000_000)
        producer.produce(TOPIC, key=TEST_TICKER.encode(), value=json.dumps(b).encode())

    # 1 shock bar — +5% move, 10× volume — should trigger BOTH return_zscore and volume_spike alerts
    shock_ts = start + timedelta(minutes=40)
    shock = _bar(ts=shock_ts, close=105.0, volume=10_000_000)
    producer.produce(TOPIC, key=TEST_TICKER.encode(), value=json.dumps(shock).encode())

    # 1 bar on the NEXT session (day 2) — should trigger gap alert (last close 105 → open 100 = -4.76%)
    day2 = (start + timedelta(days=1)).replace(hour=13, minute=30)
    gap_bar = _bar(ts=day2, close=100.0, volume=1_000_000, open_price=100.0)
    producer.produce(TOPIC, key=TEST_TICKER.encode(), value=json.dumps(gap_bar).encode())

    producer.flush(timeout=10)

    # Poll the DB for up to 30s — scores should populate first, alerts right after.
    deadline = time.monotonic() + 30
    rules_seen: set[str] = set()
    with psycopg.connect(POSTGRES_DSN) as conn:
        while time.monotonic() < deadline:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT rule FROM latest_scores WHERE ticker = %s",
                    (TEST_TICKER,),
                )
                rules_seen = {r[0] for r in cur.fetchall()}
            if rules_seen == {"return_zscore", "volume_spike", "gap"}:
                break
            conn.rollback()
            time.sleep(1)

    assert rules_seen == {"return_zscore", "volume_spike", "gap"}, (
        f"expected all 3 rules in latest_scores, got {rules_seen}"
    )

    # Verify leaderboards expose our ticker at the top for each rule.
    with psycopg.connect(POSTGRES_DSN) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT ticker FROM v_top_return_zscore LIMIT 1")
            assert cur.fetchone()[0] == TEST_TICKER
            cur.execute("SELECT ticker FROM v_top_volume_spike LIMIT 1")
            assert cur.fetchone()[0] == TEST_TICKER
            cur.execute("SELECT ticker FROM v_top_gap LIMIT 1")
            assert cur.fetchone()[0] == TEST_TICKER

    # Verify all 3 alert kinds landed in alerts history.
    with psycopg.connect(POSTGRES_DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT rule FROM alerts WHERE ticker = %s",
                (TEST_TICKER,),
            )
            alert_rules = {r[0] for r in cur.fetchall()}
    assert alert_rules == {"return_zscore", "volume_spike", "gap"}, (
        f"expected all 3 alert rules in alerts, got {alert_rules}"
    )
