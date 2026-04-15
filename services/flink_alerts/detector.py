"""Stateful per-ticker detector — wraps pure rule functions with Flink state.

Flink runtime contract
----------------------
- Input: JSON string (the raw ``intraday-data`` Kafka value).
- Main output: JSON string for ``scores.intraday`` — one record per rule
  per bar, emitted once the rolling window is warm.
- Side output (tag ``alerts``): JSON string for ``alerts.intraday`` —
  emitted only when a rule breaches its threshold.

Per-ticker state
----------------
- ``last_close``           ValueState<float>  — needed to compute log return.
- ``recent_returns``       ListState<float>   — rolling window of last N returns.
- ``recent_volumes``       ListState<float>   — rolling window of last N volumes.
- ``current_session_date`` ValueState<str>    — 'YYYY-MM-DD'; detects session rollover.
- ``prev_session_close``   ValueState<float>  — snapshot of last close before rollover.
"""

from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timezone
from typing import Any

from pyflink.common import Types
from pyflink.datastream import KeyedProcessFunction, OutputTag
from pyflink.datastream.state import ListStateDescriptor, ValueStateDescriptor

from services.alerts.schema import (
    RULE_GAP,
    RULE_RETURN_ZSCORE,
    RULE_VOLUME_SPIKE,
)
from services.flink_alerts.config import FlinkAlertsConfig
from services.flink_alerts.rules import (
    compute_gap,
    compute_return_zscore,
    compute_volume_spike,
)
from services.flink_alerts.sinks import encode_payload

ALERTS_TAG = OutputTag("alerts", Types.STRING())

log = logging.getLogger("flink_alerts.detector")


def _parse_dt(raw: Any) -> datetime | None:
    if raw is None:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _safe_float(raw: Any) -> float | None:
    if raw is None:
        return None
    try:
        f = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return f


class AnomalyDetector(KeyedProcessFunction):
    """Per-ticker stateful detector; yields scores (main) + alerts (side-output).

    The boundary sanitation (``_parse_dt`` / ``_safe_float``) ensures the pure
    rule functions never see nan/inf/None. Downstream functions can trust
    their inputs.
    """

    def __init__(self, cfg: FlinkAlertsConfig) -> None:
        self.cfg = cfg
        self._last_close = None
        self._returns = None
        self._volumes = None
        self._session_date = None
        self._prev_close = None

    def open(self, runtime_context):  # noqa: ARG002 — Flink signature
        self._last_close = runtime_context.get_state(
            ValueStateDescriptor("last_close", Types.DOUBLE())
        )
        self._returns = runtime_context.get_list_state(
            ListStateDescriptor("recent_returns", Types.DOUBLE())
        )
        self._volumes = runtime_context.get_list_state(
            ListStateDescriptor("recent_volumes", Types.DOUBLE())
        )
        self._session_date = runtime_context.get_state(
            ValueStateDescriptor("current_session_date", Types.STRING())
        )
        self._prev_close = runtime_context.get_state(
            ValueStateDescriptor("prev_session_close", Types.DOUBLE())
        )

    def process_element(self, value: str, ctx):
        try:
            record = json.loads(value)
        except json.JSONDecodeError:
            log.warning("json_decode_failed", extra={"raw_len": len(value)})
            return

        ticker = record.get("ticker")
        dt = _parse_dt(record.get("Datetime"))
        close = _safe_float(record.get("Close"))
        open_ = _safe_float(record.get("Open"))
        volume = _safe_float(record.get("Volume"))
        if ticker is None or dt is None or close is None or open_ is None:
            return

        ts_iso = dt.isoformat()
        session = dt.date().isoformat()
        last_close = self._last_close.value()
        prior_session = self._session_date.value()

        # --- Session rollover: snapshot prev close, clear windows, emit gap.
        if prior_session is not None and prior_session != session:
            prev_close = last_close
            if prev_close is not None:
                self._prev_close.update(prev_close)
            self._returns.clear()
            self._volumes.clear()
            gap = compute_gap(session_open=open_, prev_session_close=prev_close)
            if gap is not None:
                score = {
                    "ticker": ticker, "ts": ts_iso, "rule": RULE_GAP,
                    "value": gap, "abs_value": abs(gap),
                    "context": {"session_open": open_, "prev_session_close": prev_close},
                }
                yield encode_payload(score)
                if abs(gap) > self.cfg.gap_threshold_pct:
                    severity = "critical" if abs(gap) > self.cfg.gap_critical_threshold_pct else "warn"
                    alert = {
                        "ticker": ticker, "ts": ts_iso, "rule": RULE_GAP,
                        "value": gap, "threshold": self.cfg.gap_threshold_pct,
                        "severity": severity,
                        "context": {"session_open": open_, "prev_session_close": prev_close},
                    }
                    ctx.output(ALERTS_TAG, encode_payload(alert))
        self._session_date.update(session)

        # --- Return z-score.
        if last_close is not None and last_close > 0.0:
            log_return = math.log(close / last_close)
            window = list(self._returns.get() or [])
            z = compute_return_zscore(
                current_return=log_return, window=window,
                min_window=self.cfg.min_window_n,
            )
            if z is not None:
                score = {
                    "ticker": ticker, "ts": ts_iso, "rule": RULE_RETURN_ZSCORE,
                    "value": z, "abs_value": abs(z),
                    "context": {"close": close, "log_return": log_return,
                                "window_n": len(window)},
                }
                yield encode_payload(score)
                if abs(z) > self.cfg.z_threshold:
                    alert = {
                        "ticker": ticker, "ts": ts_iso, "rule": RULE_RETURN_ZSCORE,
                        "value": z, "threshold": self.cfg.z_threshold,
                        "severity": "warn",
                        "context": {"close": close, "log_return": log_return,
                                    "window_n": len(window)},
                    }
                    ctx.output(ALERTS_TAG, encode_payload(alert))
            window.append(log_return)
            if len(window) > self.cfg.rolling_window_n:
                window = window[-self.cfg.rolling_window_n:]
            self._returns.update(window)

        # --- Volume spike.
        if volume is not None and volume >= 0:
            window_v = list(self._volumes.get() or [])
            ratio = compute_volume_spike(
                current_volume=volume, window=window_v,
                min_window=self.cfg.min_window_n,
            )
            if ratio is not None:
                score = {
                    "ticker": ticker, "ts": ts_iso, "rule": RULE_VOLUME_SPIKE,
                    "value": ratio, "abs_value": ratio,
                    "context": {"volume": volume, "window_n": len(window_v)},
                }
                yield encode_payload(score)
                if ratio > self.cfg.volume_spike_k:
                    alert = {
                        "ticker": ticker, "ts": ts_iso, "rule": RULE_VOLUME_SPIKE,
                        "value": ratio, "threshold": self.cfg.volume_spike_k,
                        "severity": "warn",
                        "context": {"volume": volume, "window_n": len(window_v)},
                    }
                    ctx.output(ALERTS_TAG, encode_payload(alert))
            window_v.append(volume)
            if len(window_v) > self.cfg.rolling_window_n:
                window_v = window_v[-self.cfg.rolling_window_n:]
            self._volumes.update(window_v)

        self._last_close.update(close)
