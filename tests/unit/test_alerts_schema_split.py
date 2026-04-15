"""Unit tests for alerts + scores Kafka→row converters."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from services.consumer.alerts_schema import split_alert, split_score


def _ts_iso():
    return datetime(2026, 4, 15, 14, 32, tzinfo=timezone.utc).isoformat()


def test_split_alert_returns_expected_tuple():
    record = {
        "ticker": "AAPL",
        "ts": _ts_iso(),
        "rule": "return_zscore",
        "value": 3.41,
        "threshold": 3.0,
        "severity": "warn",
        "context": {"close": 192.4, "window_n": 30},
    }
    row = split_alert(record)
    assert row[0] == "AAPL"
    assert row[1] == datetime(2026, 4, 15, 14, 32, tzinfo=timezone.utc)
    assert row[2] == "return_zscore"
    assert row[3] == pytest.approx(3.41)
    assert row[4] == pytest.approx(3.0)
    assert row[5] == "warn"
    assert json.loads(row[6]) == record["context"]


def test_split_score_returns_expected_tuple():
    record = {
        "ticker": "NVDA",
        "ts": _ts_iso(),
        "rule": "volume_spike",
        "value": 5.2,
        "abs_value": 5.2,
        "context": {"volume": 1_000_000, "window_n": 30},
    }
    row = split_score(record)
    assert row[0] == "NVDA"
    assert row[1] == "volume_spike"
    assert row[2] == datetime(2026, 4, 15, 14, 32, tzinfo=timezone.utc)
    assert row[3] == pytest.approx(5.2)
    assert row[4] == pytest.approx(5.2)
    assert json.loads(row[5]) == record["context"]


def test_split_score_context_defaults_to_empty_dict():
    record = {
        "ticker": "TSLA", "ts": _ts_iso(), "rule": "gap",
        "value": -0.02, "abs_value": 0.02,
    }
    row = split_score(record)
    assert json.loads(row[5]) == {}
