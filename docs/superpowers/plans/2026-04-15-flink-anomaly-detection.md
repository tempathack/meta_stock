# Flink Anomaly Detection & Live Leaderboards — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a PyFlink DataStream job that reads `intraday-data` Kafka, computes three anomaly metrics per bar (return z-score, volume spike, session-rollover gap), and emits two Kafka streams — continuous `scores.intraday` (every bar) and threshold-breach `alerts.intraday`. Two new Python consumers land the streams in Timescale: `alerts` (append-only history hypertable) and `latest_scores` (upsert keyed on `(ticker, rule)`). Three SQL views over `latest_scores` give live top-N leaderboards per rule.

**Architecture:** Flink (PyFlink DataStream, keyBy(ticker), KeyedProcessFunction with per-ticker rolling-window state) → two Kafka sinks → two batched-upsert consumers (reuse `services.consumer.base.BaseConsumer`) → Postgres/Timescale. All services run in the existing docker-compose stack.

**Tech Stack:** Apache Flink 1.20 (PyFlink, DataStream API), confluent-kafka (Python producer/consumer), psycopg3, Pydantic Settings, Timescale/Postgres 16, pytest (unit + integration), Docker Compose.

---

## Context for the Implementer

- This repo already ingests intraday bars via yfinance → `intraday-data` Kafka topic → `intraday_bars` hypertable. The Flink job is purely downstream of that topic.
- Message shape on `intraday-data` (one JSON message per bar per ticker) — see `services/ingestion/intraday.py` + `services/ingestion/yf_common.py`. Relevant fields for us:
  - `ticker` (str)
  - `Datetime` (ISO-8601 UTC string)
  - `Open`, `Close`, `Volume` (numbers; may be missing/null on junk bars)
- Existing consumer pattern to mirror: `services/consumer/base.py` (`BaseConsumer[Row]` with abstract `parse(record) -> Row` + `flush(rows) -> int`, DLQ + batched-flush already handled).
- Existing config pattern: `services/consumer/config.py` — subclass `ConsumerConfig`, set `model_config = SettingsConfigDict(env_prefix="…_CONSUMER_")`.
- Existing DB layer: `services/consumer/db.py` — psycopg3 sync, `sql.Composed` INSERTs, `executemany`.
- Existing SQL init: `docker/postgres/init/001_schema.sql` (bars) + `002_training_schema.sql`. Mount point is `./postgres/init:/docker-entrypoint-initdb.d:ro` in `docker-compose.yml`. Files run in alphabetical order on **first boot only**. A fresh `docker compose down -v && docker compose up -d` re-runs them; otherwise apply manually with `psql`.
- Running services are named with the `stock-` prefix (`stock-postgres`, `stock-kafka`, etc.). Compose file lives at `docker/docker-compose.yml`.
- Project Python deps in `requirements.txt`; add PyFlink only to the Flink image's own requirements (not the root one — 200 MB install).
- Commits follow conventional commits (`feat:`, `fix:`, `chore:`, `refactor:`).
- Tests live under `tests/`. There is **no** `tests/unit` or `tests/integration` split yet — create those subdirs as part of the first relevant task.

---

## File Structure

**New files:**
```
services/flink_alerts/
  __init__.py                       # package marker
  config.py                         # pydantic Settings for the Flink job
  rules.py                          # PURE functions: compute_return_zscore / volume_spike / gap
  detector.py                       # AnomalyDetector(KeyedProcessFunction) — stateful wrapper around rules
  sources.py                        # Kafka source builder (intraday-data → Row stream)
  sinks.py                          # Kafka sink builders (alerts, scores) + JSON serializers
  job.py                            # main(); wires env → source → keyBy → process → 2 sinks
  Dockerfile                        # apache/flink:1.20 + PyFlink + kafka connector JAR
  requirements.txt                  # apache-flink==1.20.*, pydantic-settings

services/consumer/
  alerts_consumer.py                # NEW: drains alerts.intraday → alerts table
  scores_consumer.py                # NEW: drains scores.intraday → latest_scores (UPSERT on (ticker, rule))
  alerts_schema.py                  # NEW: Kafka-record → DB-row converter for alerts & scores

services/alerts/                    # NEW package
  __init__.py
  schema.py                         # Final table-name constants: TABLE_ALERTS, TABLE_LATEST_SCORES, VIEW_*

scripts/
  gen_alerts_schema.py              # writes docker/postgres/init/003_alerts_schema.sql from services/alerts/schema.py

docker/postgres/init/
  003_alerts_schema.sql             # generated: alerts hypertable + latest_scores + 3 views

tests/unit/
  __init__.py
  test_rules.py                     # unit-tests the 3 pure rule functions
  test_alerts_schema_split.py       # unit-tests record→row conversion

tests/integration/
  __init__.py
  test_flink_e2e.py                 # spins up compose (or uses existing), produces synthetic bars, asserts DB state
```

**Modified files:**
- `services/consumer/__init__.py` — export new consumer classes.
- `services/consumer/config.py` — add `AlertsConsumerConfig`, `ScoresConsumerConfig`.
- `services/consumer/db.py` — add `upsert_alerts()` and `upsert_latest_scores()`.
- `services/consumer/run.py` — register `alerts` and `scores` subcommands.
- `docker/docker-compose.yml` — add `flink-jobmanager`, `flink-taskmanager`, `flink-alerts-job`, `alerts-consumer`, `scores-consumer`, named volume `flink-state`.
- `.env.example` — add Flink + new consumer env vars.

---

## Task 0: Worktree setup and scaffolding

**Files:**
- Create: `services/flink_alerts/__init__.py`
- Create: `services/alerts/__init__.py`
- Create: `tests/unit/__init__.py`
- Create: `tests/integration/__init__.py`

- [ ] **Step 1: Verify we're on a feature branch**

```bash
git status
git checkout -b feat/flink-anomaly-detection  # skip if already on it
```

Expected: clean working tree, branch `feat/flink-anomaly-detection`.

- [ ] **Step 2: Create empty package markers**

```bash
mkdir -p services/flink_alerts services/alerts tests/unit tests/integration
: > services/flink_alerts/__init__.py
: > services/alerts/__init__.py
: > tests/unit/__init__.py
: > tests/integration/__init__.py
```

- [ ] **Step 3: Commit**

```bash
git add services/flink_alerts services/alerts tests/unit tests/integration
git commit -m "chore: scaffold flink_alerts + alerts packages and test subdirs"
```

---

## Task 1: Alerts schema constants + SQL generator + DDL

**Files:**
- Create: `services/alerts/schema.py`
- Create: `scripts/gen_alerts_schema.py`
- Create: `docker/postgres/init/003_alerts_schema.sql` (generated)

- [ ] **Step 1: Write the schema module (single source of truth)**

Create `services/alerts/schema.py`:

```python
"""Canonical table/view names for the alerts + scores subsystem.

Single source of truth for the Postgres DDL used by the Flink anomaly
pipeline. ``scripts/gen_alerts_schema.py`` reads from here and writes
``docker/postgres/init/003_alerts_schema.sql``. In-code SQL must import
names from here rather than string-repeating them.
"""

from __future__ import annotations

from typing import Final

TABLE_ALERTS: Final = "alerts"
TABLE_LATEST_SCORES: Final = "latest_scores"

VIEW_TOP_RETURN_ZSCORE: Final = "v_top_return_zscore"
VIEW_TOP_VOLUME_SPIKE: Final = "v_top_volume_spike"
VIEW_TOP_GAP: Final = "v_top_gap"

RULE_RETURN_ZSCORE: Final = "return_zscore"
RULE_VOLUME_SPIKE: Final = "volume_spike"
RULE_GAP: Final = "gap"

RULES: Final = (RULE_RETURN_ZSCORE, RULE_VOLUME_SPIKE, RULE_GAP)

ALERT_COLUMNS: Final = (
    "ticker", "ts", "rule", "value", "threshold", "severity", "context",
)

LATEST_SCORE_COLUMNS: Final = (
    "ticker", "rule", "ts", "value", "abs_value", "context",
)
```

- [ ] **Step 2: Write the SQL generator**

Create `scripts/gen_alerts_schema.py`:

```python
"""Generate docker/postgres/init/003_alerts_schema.sql from services.alerts.schema.

Run: python -m scripts.gen_alerts_schema
Idempotent — overwrites the output file.
"""

from __future__ import annotations

from pathlib import Path

from services.alerts.schema import (
    RULE_GAP,
    RULE_RETURN_ZSCORE,
    RULE_VOLUME_SPIKE,
    TABLE_ALERTS,
    TABLE_LATEST_SCORES,
    VIEW_TOP_GAP,
    VIEW_TOP_RETURN_ZSCORE,
    VIEW_TOP_VOLUME_SPIKE,
)

OUT = Path("docker/postgres/init/003_alerts_schema.sql")

SQL = f"""-- Generated by scripts/gen_alerts_schema.py. Do not edit by hand.
-- Source of truth: services/alerts/schema.py

CREATE TABLE IF NOT EXISTS {TABLE_ALERTS} (
  ticker      TEXT        NOT NULL,
  ts          TIMESTAMPTZ NOT NULL,
  rule        TEXT        NOT NULL,
  value       DOUBLE PRECISION NOT NULL,
  threshold   DOUBLE PRECISION NOT NULL,
  severity    TEXT        NOT NULL,
  context     JSONB,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (ticker, ts, rule),
  CONSTRAINT alerts_rule_chk CHECK (rule IN ('{RULE_RETURN_ZSCORE}','{RULE_VOLUME_SPIKE}','{RULE_GAP}'))
);
SELECT create_hypertable('{TABLE_ALERTS}', 'ts', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS alerts_ticker_ts_idx ON {TABLE_ALERTS} (ticker, ts DESC);
CREATE INDEX IF NOT EXISTS alerts_rule_ts_idx   ON {TABLE_ALERTS} (rule,   ts DESC);

CREATE TABLE IF NOT EXISTS {TABLE_LATEST_SCORES} (
  ticker      TEXT        NOT NULL,
  rule        TEXT        NOT NULL,
  ts          TIMESTAMPTZ NOT NULL,
  value       DOUBLE PRECISION NOT NULL,
  abs_value   DOUBLE PRECISION NOT NULL,
  context     JSONB,
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (ticker, rule),
  CONSTRAINT latest_scores_rule_chk CHECK (rule IN ('{RULE_RETURN_ZSCORE}','{RULE_VOLUME_SPIKE}','{RULE_GAP}'))
);
CREATE INDEX IF NOT EXISTS latest_scores_rule_abs_idx ON {TABLE_LATEST_SCORES} (rule, abs_value DESC);
CREATE INDEX IF NOT EXISTS latest_scores_rule_val_idx ON {TABLE_LATEST_SCORES} (rule, value DESC);

CREATE OR REPLACE VIEW {VIEW_TOP_RETURN_ZSCORE} AS
SELECT ticker, ts, value, abs_value, context, updated_at
FROM   {TABLE_LATEST_SCORES}
WHERE  rule = '{RULE_RETURN_ZSCORE}'
ORDER  BY abs_value DESC;

CREATE OR REPLACE VIEW {VIEW_TOP_VOLUME_SPIKE} AS
SELECT ticker, ts, value, abs_value, context, updated_at
FROM   {TABLE_LATEST_SCORES}
WHERE  rule = '{RULE_VOLUME_SPIKE}'
ORDER  BY value DESC;

CREATE OR REPLACE VIEW {VIEW_TOP_GAP} AS
SELECT ticker, ts, value, abs_value, context, updated_at
FROM   {TABLE_LATEST_SCORES}
WHERE  rule = '{RULE_GAP}'
ORDER  BY abs_value DESC;
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(SQL)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Run the generator**

```bash
python -m scripts.gen_alerts_schema
```

Expected: `wrote docker/postgres/init/003_alerts_schema.sql` printed; file exists with the DDL above.

- [ ] **Step 4: Apply the SQL to the running database**

```bash
docker exec -i stock-postgres psql -U stock -d stock < docker/postgres/init/003_alerts_schema.sql
```

Expected output: `CREATE TABLE`, `create_hypertable`, `CREATE INDEX`, `CREATE VIEW` lines with no errors. (`CREATE TABLE IF NOT EXISTS` is idempotent; re-running is safe.)

- [ ] **Step 5: Verify the tables and views exist**

```bash
docker exec stock-postgres psql -U stock -d stock -c "\d+ alerts" | head -20
docker exec stock-postgres psql -U stock -d stock -c "\d+ latest_scores" | head -20
docker exec stock-postgres psql -U stock -d stock -c "\dv v_top_*"
```

Expected: both tables listed with declared columns; three views `v_top_return_zscore`, `v_top_volume_spike`, `v_top_gap` listed.

- [ ] **Step 6: Commit**

```bash
git add services/alerts/ scripts/gen_alerts_schema.py docker/postgres/init/003_alerts_schema.sql
git commit -m "feat: add alerts + latest_scores schema and SQL generator"
```

---

## Task 2: Pure rule functions (TDD)

**Files:**
- Create: `tests/unit/test_rules.py`
- Create: `services/flink_alerts/rules.py`

Rationale: pure functions, no Flink runtime dependency, trivially unit-testable. This is where correctness is locked in; the `KeyedProcessFunction` in the next task is a thin stateful wrapper.

- [ ] **Step 1: Write the failing tests**

Create `tests/unit/test_rules.py`:

```python
"""Unit tests for the three pure anomaly-rule functions."""

from __future__ import annotations

import math

import pytest

from services.flink_alerts.rules import (
    compute_gap,
    compute_return_zscore,
    compute_volume_spike,
)


# ---- compute_return_zscore ------------------------------------------------


def test_return_zscore_returns_none_when_window_too_short():
    assert compute_return_zscore(current_return=0.01, window=[0.001, 0.002]) is None


def test_return_zscore_returns_none_when_std_zero():
    # constant series → std == 0 → z undefined
    assert compute_return_zscore(current_return=0.01, window=[0.0] * 30) is None


def test_return_zscore_positive_for_large_positive_return():
    window = [0.0005 * ((-1) ** i) for i in range(30)]  # tiny oscillation, ~0 mean, tiny std
    z = compute_return_zscore(current_return=0.02, window=window)
    assert z is not None and z > 5.0


def test_return_zscore_negative_for_large_negative_return():
    window = [0.0005 * ((-1) ** i) for i in range(30)]
    z = compute_return_zscore(current_return=-0.02, window=window)
    assert z is not None and z < -5.0


# ---- compute_volume_spike -------------------------------------------------


def test_volume_spike_returns_none_when_window_too_short():
    assert compute_volume_spike(current_volume=1_000_000, window=[100]) is None


def test_volume_spike_returns_none_when_mean_zero():
    assert compute_volume_spike(current_volume=100, window=[0] * 30) is None


def test_volume_spike_ratio_matches_manual_calc():
    window = [100] * 30
    ratio = compute_volume_spike(current_volume=500, window=window)
    assert ratio == pytest.approx(5.0)


# ---- compute_gap ----------------------------------------------------------


def test_gap_returns_none_when_prev_close_is_none():
    assert compute_gap(session_open=100.0, prev_session_close=None) is None


def test_gap_returns_none_when_prev_close_zero():
    assert compute_gap(session_open=100.0, prev_session_close=0.0) is None


def test_gap_positive_for_gap_up():
    g = compute_gap(session_open=103.0, prev_session_close=100.0)
    assert g == pytest.approx(0.03)


def test_gap_negative_for_gap_down():
    g = compute_gap(session_open=97.0, prev_session_close=100.0)
    assert g == pytest.approx(-0.03)


def test_gap_finite_when_both_valid():
    g = compute_gap(session_open=100.0, prev_session_close=99.0)
    assert g is not None and math.isfinite(g)
```

- [ ] **Step 2: Run to verify tests fail (module doesn't exist yet)**

```bash
pytest tests/unit/test_rules.py -v
```

Expected: `ModuleNotFoundError: No module named 'services.flink_alerts.rules'`.

- [ ] **Step 3: Implement the rules module**

Create `services/flink_alerts/rules.py`:

```python
"""Pure anomaly-rule functions — no Flink runtime dependency.

Each function takes the minimal state it needs (current value + a window)
and returns the metric value, or ``None`` when undefined (too-short window,
zero std/mean, null previous close). The stateful ``AnomalyDetector``
(detector.py) manages the windows; this module is deliberately trivial so
it is trivially testable.
"""

from __future__ import annotations

import math
from statistics import fmean, pstdev
from typing import Sequence


def compute_return_zscore(
    current_return: float,
    window: Sequence[float],
    min_window: int = 20,
) -> float | None:
    """Z-score of ``current_return`` against the rolling ``window``.

    Returns ``None`` if ``len(window) < min_window`` or the window's
    population std is zero (z undefined).
    """
    if len(window) < min_window:
        return None
    mu = fmean(window)
    sigma = pstdev(window)
    if sigma == 0.0 or not math.isfinite(sigma):
        return None
    return (current_return - mu) / sigma


def compute_volume_spike(
    current_volume: float,
    window: Sequence[float],
    min_window: int = 20,
) -> float | None:
    """Ratio of ``current_volume`` to the rolling mean of ``window``.

    Returns ``None`` if window too short or rolling mean is zero.
    """
    if len(window) < min_window:
        return None
    mu = fmean(window)
    if mu <= 0.0 or not math.isfinite(mu):
        return None
    return current_volume / mu


def compute_gap(
    session_open: float,
    prev_session_close: float | None,
) -> float | None:
    """Relative gap between ``session_open`` and ``prev_session_close``.

    Returns ``None`` if ``prev_session_close`` is ``None`` or zero. Signed:
    positive = gap up, negative = gap down.
    """
    if prev_session_close is None or prev_session_close == 0.0:
        return None
    return (session_open - prev_session_close) / prev_session_close
```

- [ ] **Step 4: Run tests to verify all pass**

```bash
pytest tests/unit/test_rules.py -v
```

Expected: 11 passed.

- [ ] **Step 5: Commit**

```bash
git add services/flink_alerts/rules.py tests/unit/test_rules.py
git commit -m "feat: pure anomaly rule functions with unit tests"
```

---

## Task 3: Flink job config + Kafka source/sink builders

**Files:**
- Create: `services/flink_alerts/config.py`
- Create: `services/flink_alerts/sources.py`
- Create: `services/flink_alerts/sinks.py`

Pure module wiring — no behavior to test in isolation (Flink runtime required), but defined now so Task 4's `detector.py` and Task 5's `job.py` have clean imports.

- [ ] **Step 1: Write the config module**

Create `services/flink_alerts/config.py`:

```python
"""Pydantic settings for the PyFlink anomaly job.

All values are env-driven via the ``FLINK_ALERTS_`` prefix. Defaults pin
the stable Kafka topic names and a reasonable rolling window; thresholds
can be tuned via env without redeploying.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class FlinkAlertsConfig(BaseSettings):
    kafka_bootstrap_servers: str = "kafka:9092"
    source_topic: str = "intraday-data"
    alerts_sink_topic: str = "alerts.intraday"
    scores_sink_topic: str = "scores.intraday"
    consumer_group: str = "flink-alerts"

    parallelism: int = 4
    checkpoint_interval_ms: int = 10_000

    rolling_window_n: int = 30
    min_window_n: int = 20  # below this, rules return None (warm-up)

    z_threshold: float = 3.0
    volume_spike_k: float = 3.0
    gap_threshold_pct: float = 0.02

    model_config = SettingsConfigDict(env_prefix="FLINK_ALERTS_", extra="ignore")
```

- [ ] **Step 2: Write the Kafka source builder**

Create `services/flink_alerts/sources.py`:

```python
"""Kafka source builder for the intraday-data topic.

Deserializes messages as UTF-8 strings; parsing to JSON happens inside
the ``AnomalyDetector`` so malformed messages can be logged and skipped
without tearing down the pipeline.
"""

from __future__ import annotations

from pyflink.common import WatermarkStrategy
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import DataStream, StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import KafkaOffsetsInitializer, KafkaSource

from services.flink_alerts.config import FlinkAlertsConfig


def build_source(
    env: StreamExecutionEnvironment,
    cfg: FlinkAlertsConfig,
) -> DataStream:
    source = (
        KafkaSource.builder()
        .set_bootstrap_servers(cfg.kafka_bootstrap_servers)
        .set_topics(cfg.source_topic)
        .set_group_id(cfg.consumer_group)
        .set_starting_offsets(KafkaOffsetsInitializer.latest())
        .set_value_only_deserializer(SimpleStringSchema())
        .build()
    )
    return env.from_source(
        source=source,
        watermark_strategy=WatermarkStrategy.no_watermarks(),
        source_name="intraday-data-source",
    )
```

- [ ] **Step 3: Write the Kafka sink builders**

Create `services/flink_alerts/sinks.py`:

```python
"""Kafka sink builders for alerts.intraday and scores.intraday.

Both sinks accept already-serialized JSON strings and publish with the
ticker as the record key so downstream consumers can partition
consistently.
"""

from __future__ import annotations

import json

from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream.connectors.base import DeliveryGuarantee
from pyflink.datastream.connectors.kafka import (
    KafkaRecordSerializationSchema,
    KafkaSink,
)

from services.flink_alerts.config import FlinkAlertsConfig


def _json_sink(bootstrap: str, topic: str) -> KafkaSink:
    serializer = (
        KafkaRecordSerializationSchema.builder()
        .set_topic(topic)
        .set_value_serialization_schema(SimpleStringSchema())
        .build()
    )
    return (
        KafkaSink.builder()
        .set_bootstrap_servers(bootstrap)
        .set_record_serializer(serializer)
        .set_delivery_guarantee(DeliveryGuarantee.AT_LEAST_ONCE)
        .build()
    )


def build_alerts_sink(cfg: FlinkAlertsConfig) -> KafkaSink:
    return _json_sink(cfg.kafka_bootstrap_servers, cfg.alerts_sink_topic)


def build_scores_sink(cfg: FlinkAlertsConfig) -> KafkaSink:
    return _json_sink(cfg.kafka_bootstrap_servers, cfg.scores_sink_topic)


def encode_score(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":"))


def encode_alert(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":"))
```

- [ ] **Step 4: Sanity-check imports (runs offline because PyFlink is only imported by sources.py/sinks.py — config stands alone)**

```bash
python -c "from services.flink_alerts.config import FlinkAlertsConfig; print(FlinkAlertsConfig().model_dump())"
```

Expected: prints the default dict, no errors. (We don't try to import `sources`/`sinks` locally because PyFlink isn't in the host requirements — those modules only run inside the Flink container.)

- [ ] **Step 5: Commit**

```bash
git add services/flink_alerts/config.py services/flink_alerts/sources.py services/flink_alerts/sinks.py
git commit -m "feat: flink_alerts config + kafka source/sink builders"
```

---

## Task 4: AnomalyDetector KeyedProcessFunction (stateful)

**Files:**
- Create: `services/flink_alerts/detector.py`

Tested end-to-end via the integration test in Task 10 (Flink runtime required); unit-testing a `KeyedProcessFunction` in isolation requires heavy mocking and isn't worth it when we already have pure-function coverage.

- [ ] **Step 1: Write the detector**

Create `services/flink_alerts/detector.py`:

```python
"""Stateful per-ticker detector — wraps pure rule functions with Flink state.

Flink runtime contract:
- Input: JSON string (the raw ``intraday-data`` Kafka value).
- Output (main stream): JSON string for ``scores.intraday`` — one record per
  rule per bar, always emitted once the warm-up window is full.
- Side output (tag ``alerts``): JSON string for ``alerts.intraday`` — only
  emitted when a rule breaches its threshold.

State (keyed by ticker):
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
from services.flink_alerts.sinks import encode_alert, encode_score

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
    """Per-ticker stateful detector; emits scores (main) + alerts (side-output)."""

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

    def process_element(self, value: str, ctx: "KeyedProcessFunction.Context"):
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

        # --- Session rollover: snapshot prev close, clear windows --------
        if prior_session is not None and prior_session != session:
            prev_close = last_close  # may be None if we had no bars yesterday
            self._prev_close.update(prev_close if prev_close is not None else float("nan"))
            self._returns.clear()
            self._volumes.clear()
            gap = compute_gap(
                session_open=open_,
                prev_session_close=prev_close,
            )
            if gap is not None:
                self._emit_score(ctx, ticker, ts_iso, RULE_GAP, gap, abs(gap),
                                 {"session_open": open_, "prev_session_close": prev_close})
                if abs(gap) > self.cfg.gap_threshold_pct:
                    self._emit_alert(ctx, ticker, ts_iso, RULE_GAP, gap,
                                     self.cfg.gap_threshold_pct,
                                     {"session_open": open_, "prev_session_close": prev_close})
        self._session_date.update(session)

        # --- Return z-score ----------------------------------------------
        if last_close is not None and last_close > 0.0:
            log_return = math.log(close / last_close)
            window = list(self._returns.get() or [])
            z = compute_return_zscore(
                current_return=log_return,
                window=window,
                min_window=self.cfg.min_window_n,
            )
            if z is not None:
                self._emit_score(ctx, ticker, ts_iso, RULE_RETURN_ZSCORE, z, abs(z),
                                 {"close": close, "log_return": log_return,
                                  "window_n": len(window)})
                if abs(z) > self.cfg.z_threshold:
                    self._emit_alert(ctx, ticker, ts_iso, RULE_RETURN_ZSCORE, z,
                                     self.cfg.z_threshold,
                                     {"close": close, "log_return": log_return,
                                      "window_n": len(window)})
            window.append(log_return)
            if len(window) > self.cfg.rolling_window_n:
                window = window[-self.cfg.rolling_window_n:]
            self._returns.update(window)

        # --- Volume spike -------------------------------------------------
        if volume is not None and volume >= 0:
            window_v = list(self._volumes.get() or [])
            ratio = compute_volume_spike(
                current_volume=volume,
                window=window_v,
                min_window=self.cfg.min_window_n,
            )
            if ratio is not None:
                self._emit_score(ctx, ticker, ts_iso, RULE_VOLUME_SPIKE, ratio, ratio,
                                 {"volume": volume, "window_n": len(window_v)})
                if ratio > self.cfg.volume_spike_k:
                    self._emit_alert(ctx, ticker, ts_iso, RULE_VOLUME_SPIKE, ratio,
                                     self.cfg.volume_spike_k,
                                     {"volume": volume, "window_n": len(window_v)})
            window_v.append(volume)
            if len(window_v) > self.cfg.rolling_window_n:
                window_v = window_v[-self.cfg.rolling_window_n:]
            self._volumes.update(window_v)

        # --- Update last_close for next bar ------------------------------
        self._last_close.update(close)

    # -- emit helpers -----------------------------------------------------

    def _emit_score(self, ctx, ticker, ts_iso, rule, value, abs_value, context):
        payload = {
            "ticker": ticker, "ts": ts_iso, "rule": rule,
            "value": value, "abs_value": abs_value, "context": context,
        }
        yield_from = encode_score(payload)
        # ProcessFunction.process_element yields via return of a generator
        # — here we use ctx.output is not applicable for main stream, so
        # we rely on the caller-side collector (see below).
        _COLLECTOR.collect_main(yield_from)

    def _emit_alert(self, ctx, ticker, ts_iso, rule, value, threshold, context):
        severity = "critical" if rule == RULE_GAP and abs(value) > 0.05 else "warn"
        payload = {
            "ticker": ticker, "ts": ts_iso, "rule": rule,
            "value": value, "threshold": threshold,
            "severity": severity, "context": context,
        }
        ctx.output(ALERTS_TAG, encode_alert(payload))


# NOTE: PyFlink's ProcessFunction needs `yield` from process_element for
# main-stream output. The class above is rewritten in the next code block
# to use a generator style — keeping the helper methods but inlining the
# yields so Flink can collect them.
```

**IMPORTANT:** PyFlink `KeyedProcessFunction.process_element` must be a generator — it *yields* main-stream records and uses `ctx.output(tag, v)` for side outputs. The helper-method pattern above does not work verbatim. Replace the class body with the following **single cohesive generator**, then delete the placeholder ``_COLLECTOR`` reference:

```python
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

        # Session rollover
        if prior_session is not None and prior_session != session:
            prev_close = last_close
            self._prev_close.update(prev_close if prev_close is not None else float("nan"))
            self._returns.clear()
            self._volumes.clear()
            gap = compute_gap(session_open=open_, prev_session_close=prev_close)
            if gap is not None:
                score = {"ticker": ticker, "ts": ts_iso, "rule": RULE_GAP,
                         "value": gap, "abs_value": abs(gap),
                         "context": {"session_open": open_, "prev_session_close": prev_close}}
                yield encode_score(score)
                if abs(gap) > self.cfg.gap_threshold_pct:
                    severity = "critical" if abs(gap) > 0.05 else "warn"
                    alert = {"ticker": ticker, "ts": ts_iso, "rule": RULE_GAP,
                             "value": gap, "threshold": self.cfg.gap_threshold_pct,
                             "severity": severity,
                             "context": {"session_open": open_, "prev_session_close": prev_close}}
                    ctx.output(ALERTS_TAG, encode_alert(alert))
        self._session_date.update(session)

        # Return z-score
        if last_close is not None and last_close > 0.0:
            log_return = math.log(close / last_close)
            window = list(self._returns.get() or [])
            z = compute_return_zscore(
                current_return=log_return, window=window,
                min_window=self.cfg.min_window_n,
            )
            if z is not None:
                score = {"ticker": ticker, "ts": ts_iso, "rule": RULE_RETURN_ZSCORE,
                         "value": z, "abs_value": abs(z),
                         "context": {"close": close, "log_return": log_return,
                                     "window_n": len(window)}}
                yield encode_score(score)
                if abs(z) > self.cfg.z_threshold:
                    alert = {"ticker": ticker, "ts": ts_iso, "rule": RULE_RETURN_ZSCORE,
                             "value": z, "threshold": self.cfg.z_threshold,
                             "severity": "warn",
                             "context": {"close": close, "log_return": log_return,
                                         "window_n": len(window)}}
                    ctx.output(ALERTS_TAG, encode_alert(alert))
            window.append(log_return)
            if len(window) > self.cfg.rolling_window_n:
                window = window[-self.cfg.rolling_window_n:]
            self._returns.update(window)

        # Volume spike
        if volume is not None and volume >= 0:
            window_v = list(self._volumes.get() or [])
            ratio = compute_volume_spike(
                current_volume=volume, window=window_v,
                min_window=self.cfg.min_window_n,
            )
            if ratio is not None:
                score = {"ticker": ticker, "ts": ts_iso, "rule": RULE_VOLUME_SPIKE,
                         "value": ratio, "abs_value": ratio,
                         "context": {"volume": volume, "window_n": len(window_v)}}
                yield encode_score(score)
                if ratio > self.cfg.volume_spike_k:
                    alert = {"ticker": ticker, "ts": ts_iso, "rule": RULE_VOLUME_SPIKE,
                             "value": ratio, "threshold": self.cfg.volume_spike_k,
                             "severity": "warn",
                             "context": {"volume": volume, "window_n": len(window_v)}}
                    ctx.output(ALERTS_TAG, encode_alert(alert))
            window_v.append(volume)
            if len(window_v) > self.cfg.rolling_window_n:
                window_v = window_v[-self.cfg.rolling_window_n:]
            self._volumes.update(window_v)

        self._last_close.update(close)
```

Delete the earlier helper-method block (`_emit_score`, `_emit_alert`, `_COLLECTOR`) — keep only the generator-style `process_element` above alongside `open()` and `__init__`.

- [ ] **Step 2: Ensure constants align with schema module**

Verify `RULE_GAP`, `RULE_RETURN_ZSCORE`, `RULE_VOLUME_SPIKE` match `services/alerts/schema.py`. They must — both import from there.

- [ ] **Step 3: Commit**

```bash
git add services/flink_alerts/detector.py
git commit -m "feat: AnomalyDetector KeyedProcessFunction with per-ticker state"
```

---

## Task 5: Flink job entrypoint

**Files:**
- Create: `services/flink_alerts/job.py`

- [ ] **Step 1: Write the job**

Create `services/flink_alerts/job.py`:

```python
"""Entrypoint for the PyFlink anomaly job.

Submitted inside the Flink container via:
    flink run -py /opt/job/services/flink_alerts/job.py
"""

from __future__ import annotations

import json
import logging

from pyflink.common import Types
from pyflink.datastream import StreamExecutionEnvironment

from services.common.logging import configure_json_logging
from services.flink_alerts.config import FlinkAlertsConfig
from services.flink_alerts.detector import ALERTS_TAG, AnomalyDetector
from services.flink_alerts.sinks import build_alerts_sink, build_scores_sink
from services.flink_alerts.sources import build_source

log = logging.getLogger("flink_alerts.job")


def _extract_ticker(value: str) -> str:
    # Fast-path: only parse enough to route; full parse happens in detector.
    try:
        return str(json.loads(value).get("ticker", "__unknown__"))
    except (json.JSONDecodeError, AttributeError):
        return "__unknown__"


def main() -> None:
    configure_json_logging()
    cfg = FlinkAlertsConfig()
    log.info("flink_job_start", extra=cfg.model_dump())

    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(cfg.parallelism)
    env.enable_checkpointing(cfg.checkpoint_interval_ms)

    source_stream = build_source(env, cfg)
    keyed = source_stream.key_by(_extract_ticker, key_type=Types.STRING())
    processed = keyed.process(AnomalyDetector(cfg), output_type=Types.STRING())

    processed.sink_to(build_scores_sink(cfg)).name("scores-sink")
    processed.get_side_output(ALERTS_TAG).sink_to(build_alerts_sink(cfg)).name("alerts-sink")

    env.execute("intraday-anomalies")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add services/flink_alerts/job.py
git commit -m "feat: flink job entrypoint wiring source → detector → two sinks"
```

---

## Task 6: Flink Docker image + requirements

**Files:**
- Create: `services/flink_alerts/requirements.txt`
- Create: `services/flink_alerts/Dockerfile`

- [ ] **Step 1: Write the Flink requirements**

Create `services/flink_alerts/requirements.txt`:

```
apache-flink==1.20.*
pydantic-settings>=2.1
```

- [ ] **Step 2: Write the Dockerfile**

Create `services/flink_alerts/Dockerfile`:

```dockerfile
# syntax=docker/dockerfile:1.6
FROM apache/flink:1.20-scala_2.12-java17

ARG FLINK_KAFKA_CONNECTOR_VERSION=3.2.0-1.19
ARG KAFKA_CLIENTS_VERSION=3.7.0

USER root

# Python runtime for PyFlink
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-pip python3-venv \
  && ln -sf /usr/bin/python3 /usr/bin/python \
  && rm -rf /var/lib/apt/lists/*

# Kafka connector JAR into Flink's classpath
RUN curl -fSL -o /opt/flink/lib/flink-sql-connector-kafka-${FLINK_KAFKA_CONNECTOR_VERSION}.jar \
      https://repo.maven.apache.org/maven2/org/apache/flink/flink-sql-connector-kafka/${FLINK_KAFKA_CONNECTOR_VERSION}/flink-sql-connector-kafka-${FLINK_KAFKA_CONNECTOR_VERSION}.jar

WORKDIR /opt/job
COPY services/flink_alerts/requirements.txt /opt/job/requirements.txt
RUN pip install --no-cache-dir --break-system-packages -r /opt/job/requirements.txt

# Copy our source (context: repo root — see compose build.context)
COPY services /opt/job/services
ENV PYTHONPATH=/opt/job

USER flink
```

- [ ] **Step 3: Commit**

```bash
git add services/flink_alerts/Dockerfile services/flink_alerts/requirements.txt
git commit -m "feat: PyFlink image with Kafka connector and job source"
```

---

## Task 7: Alerts / scores DB upsert helpers

**Files:**
- Modify: `services/consumer/db.py`

- [ ] **Step 1: Add upsert functions**

Append to `services/consumer/db.py` (keep all existing code intact):

```python
_ALERTS_UPSERT = sql.SQL(
    "INSERT INTO alerts (ticker, ts, rule, value, threshold, severity, context) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb) "
    "ON CONFLICT (ticker, ts, rule) DO UPDATE SET "
    "value=EXCLUDED.value, threshold=EXCLUDED.threshold, "
    "severity=EXCLUDED.severity, context=EXCLUDED.context, created_at=now()"
)

_LATEST_SCORES_UPSERT = sql.SQL(
    "INSERT INTO latest_scores (ticker, rule, ts, value, abs_value, context) "
    "VALUES (%s, %s, %s, %s, %s, %s::jsonb) "
    "ON CONFLICT (ticker, rule) DO UPDATE SET "
    "ts=EXCLUDED.ts, value=EXCLUDED.value, abs_value=EXCLUDED.abs_value, "
    "context=EXCLUDED.context, updated_at=now() "
    "WHERE EXCLUDED.ts >= latest_scores.ts"
)


def upsert_alerts(
    conn: psycopg.Connection,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_ALERTS_UPSERT, rows)
    return len(rows)


def upsert_latest_scores(
    conn: psycopg.Connection,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_LATEST_SCORES_UPSERT, rows)
    return len(rows)
```

- [ ] **Step 2: Commit**

```bash
git add services/consumer/db.py
git commit -m "feat: psycopg upsert helpers for alerts and latest_scores"
```

---

## Task 8: Schema-split for alerts/scores payloads (TDD)

**Files:**
- Create: `tests/unit/test_alerts_schema_split.py`
- Create: `services/consumer/alerts_schema.py`

- [ ] **Step 1: Write failing tests**

Create `tests/unit/test_alerts_schema_split.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/unit/test_alerts_schema_split.py -v
```

Expected: `ModuleNotFoundError: No module named 'services.consumer.alerts_schema'`.

- [ ] **Step 3: Implement the converter**

Create `services/consumer/alerts_schema.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify pass**

```bash
pytest tests/unit/test_alerts_schema_split.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add services/consumer/alerts_schema.py tests/unit/test_alerts_schema_split.py
git commit -m "feat: alerts/scores record→row converters with unit tests"
```

---

## Task 9: Alerts + scores consumer classes

**Files:**
- Modify: `services/consumer/config.py`
- Create: `services/consumer/alerts_consumer.py`
- Create: `services/consumer/scores_consumer.py`
- Modify: `services/consumer/__init__.py`

- [ ] **Step 1: Add consumer config classes**

Append to `services/consumer/config.py`:

```python
class AlertsConsumerConfig(ConsumerConfig):
    source_name: str = "alerts_consumer"
    kafka_topic: str = "alerts.intraday"
    kafka_group_id: str = "alerts-consumer"
    batch_size: int = 200
    idle_flush_sec: float = 2.0

    model_config = SettingsConfigDict(env_prefix="ALERTS_CONSUMER_", extra="ignore")


class ScoresConsumerConfig(ConsumerConfig):
    source_name: str = "scores_consumer"
    kafka_topic: str = "scores.intraday"
    kafka_group_id: str = "scores-consumer"
    batch_size: int = 500
    idle_flush_sec: float = 0.5   # fast refresh for leaderboards

    model_config = SettingsConfigDict(env_prefix="SCORES_CONSUMER_", extra="ignore")
```

- [ ] **Step 2: Create the alerts consumer**

Create `services/consumer/alerts_consumer.py`:

```python
"""Consumer: alerts.intraday → Postgres alerts hypertable."""

from __future__ import annotations

from typing import Any, Sequence

from services.consumer.alerts_schema import split_alert
from services.consumer.base import BaseConsumer
from services.consumer.config import AlertsConsumerConfig
from services.consumer.db import upsert_alerts


class AlertsConsumer(BaseConsumer[tuple]):
    config_cls = AlertsConsumerConfig

    def parse(self, payload: dict[str, Any]) -> tuple:
        return split_alert(payload)

    def flush(self, rows: Sequence[tuple]) -> int:
        n = upsert_alerts(self._conn, rows)  # type: ignore[arg-type]
        self._conn.commit()  # type: ignore[union-attr]
        self.log.info("alerts_upserted", extra={"count": n})
        return n
```

- [ ] **Step 3: Create the scores consumer**

Create `services/consumer/scores_consumer.py`:

```python
"""Consumer: scores.intraday → Postgres latest_scores (upsert on (ticker, rule))."""

from __future__ import annotations

from typing import Any, Sequence

from services.consumer.alerts_schema import split_score
from services.consumer.base import BaseConsumer
from services.consumer.config import ScoresConsumerConfig
from services.consumer.db import upsert_latest_scores


class ScoresConsumer(BaseConsumer[tuple]):
    config_cls = ScoresConsumerConfig

    def parse(self, payload: dict[str, Any]) -> tuple:
        return split_score(payload)

    def flush(self, rows: Sequence[tuple]) -> int:
        n = upsert_latest_scores(self._conn, rows)  # type: ignore[arg-type]
        self._conn.commit()  # type: ignore[union-attr]
        self.log.info("scores_upserted", extra={"count": n})
        return n
```

- [ ] **Step 4: Export from the package**

Replace `services/consumer/__init__.py` with:

```python
from services.consumer.alerts_consumer import AlertsConsumer
from services.consumer.base import BaseConsumer
from services.consumer.bars_consumer import HistoricalBarsConsumer, IntradayBarsConsumer
from services.consumer.config import (
    AlertsConsumerConfig,
    ConsumerConfig,
    FredConsumerConfig,
    HistoricalConsumerConfig,
    IntradayConsumerConfig,
    ScoresConsumerConfig,
)
from services.consumer.fred_consumer import FredObservationsConsumer
from services.consumer.scores_consumer import ScoresConsumer

__all__ = [
    "BaseConsumer",
    "ConsumerConfig",
    "IntradayConsumerConfig",
    "HistoricalConsumerConfig",
    "FredConsumerConfig",
    "AlertsConsumerConfig",
    "ScoresConsumerConfig",
    "IntradayBarsConsumer",
    "HistoricalBarsConsumer",
    "FredObservationsConsumer",
    "AlertsConsumer",
    "ScoresConsumer",
]
```

- [ ] **Step 5: Smoke-test imports**

```bash
python -c "from services.consumer import AlertsConsumer, ScoresConsumer; print('ok')"
```

Expected: prints `ok`.

- [ ] **Step 6: Commit**

```bash
git add services/consumer/config.py services/consumer/alerts_consumer.py services/consumer/scores_consumer.py services/consumer/__init__.py
git commit -m "feat: alerts and scores consumers (Kafka → Postgres)"
```

---

## Task 10: Wire consumers into run.py CLI

**Files:**
- Modify: `services/consumer/run.py`

- [ ] **Step 1: Replace run.py**

Overwrite `services/consumer/run.py`:

```python
"""CLI entrypoint: ``python -m services.consumer.run {intraday|historical|fred|alerts|scores}``."""

from __future__ import annotations

import argparse
import sys

from services.common.logging import configure_json_logging
from services.consumer import (
    AlertsConsumer,
    FredObservationsConsumer,
    HistoricalBarsConsumer,
    IntradayBarsConsumer,
    ScoresConsumer,
)

_KINDS = {
    "intraday": IntradayBarsConsumer,
    "historical": HistoricalBarsConsumer,
    "fred": FredObservationsConsumer,
    "alerts": AlertsConsumer,
    "scores": ScoresConsumer,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="services.consumer.run")
    parser.add_argument("kind", choices=sorted(_KINDS.keys()))
    args = parser.parse_args(argv)

    configure_json_logging()
    cls = _KINDS[args.kind]
    cls().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Sanity-check argparse**

```bash
python -m services.consumer.run --help
```

Expected: usage line lists `{alerts,fred,historical,intraday,scores}`.

- [ ] **Step 3: Commit**

```bash
git add services/consumer/run.py
git commit -m "feat: register alerts and scores subcommands in consumer CLI"
```

---

## Task 11: docker-compose services + env.example

**Files:**
- Modify: `docker/docker-compose.yml`
- Modify: `.env.example`

- [ ] **Step 1: Append Flink + consumer services to compose**

Append to `docker/docker-compose.yml` (before the final `volumes:` block), so the `services:` section grows and add the new volume:

```yaml
  flink-jobmanager:
    image: apache/flink:1.20-scala_2.12-java17
    container_name: stock-flink-jobmanager
    restart: unless-stopped
    depends_on:
      kafka:
        condition: service_healthy
    ports:
      - "8081:8081"
    command: jobmanager
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: flink-jobmanager
        state.backend: rocksdb
        state.checkpoints.dir: file:///tmp/flink-checkpoints
        execution.checkpointing.interval: 10s
    volumes:
      - flink-state:/tmp/flink-checkpoints

  flink-taskmanager:
    image: apache/flink:1.20-scala_2.12-java17
    container_name: stock-flink-taskmanager
    restart: unless-stopped
    depends_on:
      flink-jobmanager:
        condition: service_started
    command: taskmanager
    scale: 1
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: flink-jobmanager
        taskmanager.numberOfTaskSlots: 4
        state.backend: rocksdb
        state.checkpoints.dir: file:///tmp/flink-checkpoints
    volumes:
      - flink-state:/tmp/flink-checkpoints

  flink-alerts-job:
    build:
      context: ..
      dockerfile: services/flink_alerts/Dockerfile
    container_name: stock-flink-alerts-job
    depends_on:
      flink-jobmanager:
        condition: service_started
      flink-taskmanager:
        condition: service_started
    environment:
      FLINK_ALERTS_KAFKA_BOOTSTRAP_SERVERS: kafka:9092
      FLINK_ALERTS_SOURCE_TOPIC: intraday-data
      FLINK_ALERTS_ALERTS_SINK_TOPIC: alerts.intraday
      FLINK_ALERTS_SCORES_SINK_TOPIC: scores.intraday
      FLINK_ALERTS_CONSUMER_GROUP: flink-alerts
      FLINK_ALERTS_PARALLELISM: "4"
      FLINK_ALERTS_ROLLING_WINDOW_N: "30"
      FLINK_ALERTS_Z_THRESHOLD: "3.0"
      FLINK_ALERTS_VOLUME_SPIKE_K: "3.0"
      FLINK_ALERTS_GAP_THRESHOLD_PCT: "0.02"
    command: >
      /opt/flink/bin/flink run
      -m flink-jobmanager:8081
      -py /opt/job/services/flink_alerts/job.py
      -pyclientexec /usr/bin/python3
    restart: "no"   # one-shot submit; job persists inside the JobManager

  alerts-consumer:
    image: python:3.11-slim
    container_name: stock-alerts-consumer
    restart: unless-stopped
    depends_on:
      kafka:
        condition: service_healthy
      postgres:
        condition: service_healthy
    working_dir: /app
    volumes:
      - ..:/app:ro
    environment:
      ALERTS_CONSUMER_KAFKA_BOOTSTRAP_SERVERS: kafka:9092
      ALERTS_CONSUMER_POSTGRES_DSN: postgresql://stock:stock@postgres:5432/stock
      LOG_LEVEL: INFO
    command: >
      bash -c "pip install --no-cache-dir -r requirements.txt &&
               python -m services.consumer.run alerts"

  scores-consumer:
    image: python:3.11-slim
    container_name: stock-scores-consumer
    restart: unless-stopped
    depends_on:
      kafka:
        condition: service_healthy
      postgres:
        condition: service_healthy
    working_dir: /app
    volumes:
      - ..:/app:ro
    environment:
      SCORES_CONSUMER_KAFKA_BOOTSTRAP_SERVERS: kafka:9092
      SCORES_CONSUMER_POSTGRES_DSN: postgresql://stock:stock@postgres:5432/stock
      LOG_LEVEL: INFO
    command: >
      bash -c "pip install --no-cache-dir -r requirements.txt &&
               python -m services.consumer.run scores"
```

Add `flink-state:` under the `volumes:` block at the bottom:

```yaml
volumes:
  pgdata:
  kafkadata:
  cloudbeaver:
  flink-state:
```

- [ ] **Step 2: Add env vars to `.env.example`**

Append:

```dotenv
# -- Flink anomaly job --
FLINK_ALERTS_KAFKA_BOOTSTRAP_SERVERS=kafka:9092
FLINK_ALERTS_SOURCE_TOPIC=intraday-data
FLINK_ALERTS_ALERTS_SINK_TOPIC=alerts.intraday
FLINK_ALERTS_SCORES_SINK_TOPIC=scores.intraday
FLINK_ALERTS_CONSUMER_GROUP=flink-alerts
FLINK_ALERTS_PARALLELISM=4
FLINK_ALERTS_ROLLING_WINDOW_N=30
FLINK_ALERTS_MIN_WINDOW_N=20
FLINK_ALERTS_Z_THRESHOLD=3.0
FLINK_ALERTS_VOLUME_SPIKE_K=3.0
FLINK_ALERTS_GAP_THRESHOLD_PCT=0.02

# -- Alerts/scores consumers --
ALERTS_CONSUMER_KAFKA_BOOTSTRAP_SERVERS=kafka:9092
ALERTS_CONSUMER_POSTGRES_DSN=postgresql://stock:stock@postgres:5432/stock
SCORES_CONSUMER_KAFKA_BOOTSTRAP_SERVERS=kafka:9092
SCORES_CONSUMER_POSTGRES_DSN=postgresql://stock:stock@postgres:5432/stock
```

- [ ] **Step 3: Validate compose file**

```bash
docker compose -f docker/docker-compose.yml config >/dev/null
```

Expected: no error output.

- [ ] **Step 4: Build and boot**

```bash
docker compose -f docker/docker-compose.yml build flink-alerts-job
docker compose -f docker/docker-compose.yml up -d
docker compose -f docker/docker-compose.yml ps
```

Expected: `stock-flink-jobmanager`, `stock-flink-taskmanager`, `stock-alerts-consumer`, `stock-scores-consumer` all in `Up` state; `stock-flink-alerts-job` exits with code 0 after the submission (that's fine — the job runs inside the JobManager).

- [ ] **Step 5: Confirm the Flink job is running**

```bash
curl -s http://localhost:8081/jobs | python -m json.tool
```

Expected: at least one job with `"status": "RUNNING"`. Alternatively open `http://localhost:8081` in a browser and verify `intraday-anomalies` job is listed RUNNING.

- [ ] **Step 6: Commit**

```bash
git add docker/docker-compose.yml .env.example
git commit -m "feat: docker-compose services for Flink job and alerts/scores consumers"
```

---

## Task 12: End-to-end integration test (synthetic feed)

**Files:**
- Create: `tests/integration/test_flink_e2e.py`

- [ ] **Step 1: Write the test**

Create `tests/integration/test_flink_e2e.py`:

```python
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
```

- [ ] **Step 2: Run the test against the live stack**

```bash
pytest tests/integration/test_flink_e2e.py -v
```

Expected: 1 passed within 30s. If it times out, check:
- `docker compose logs flink-taskmanager --tail 50` — look for Python exceptions in the detector.
- `docker exec stock-kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic scores.intraday --from-beginning --max-messages 5` — confirms scores are flowing.
- `docker compose logs scores-consumer --tail 30` — confirms consumer is draining.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_flink_e2e.py
git commit -m "test: e2e integration test for flink anomaly pipeline"
```

---

## Task 13: Manual verification walk-through (no code)

Human-driven smoke test against real data — not an automated test.

- [ ] **Step 1: Run a real intraday ingest**

```bash
INTRADAY_TICKERS='["AAPL","NVDA","TSLA","GME","AMC"]' \
  python -m services.ingestion.run intraday
```

Expected: logs show bars published for 5 tickers (~390 messages each).

- [ ] **Step 2: Inspect leaderboards**

```bash
docker exec stock-postgres psql -U stock -d stock -c \
  "SELECT * FROM v_top_return_zscore LIMIT 10;"
docker exec stock-postgres psql -U stock -d stock -c \
  "SELECT * FROM v_top_volume_spike LIMIT 10;"
docker exec stock-postgres psql -U stock -d stock -c \
  "SELECT * FROM v_top_gap LIMIT 10;"
```

Expected: non-empty results; `updated_at` within the last minute.

- [ ] **Step 3: Inspect alerts history**

```bash
docker exec stock-postgres psql -U stock -d stock -c \
  "SELECT rule, COUNT(*) FROM alerts GROUP BY rule;"
```

Expected: one or more rules with non-zero counts (most volatile ticker will breach z-score or volume thresholds).

- [ ] **Step 4: Resilience check — restart the TaskManager**

```bash
docker compose -f docker/docker-compose.yml restart flink-taskmanager
sleep 20
curl -s http://localhost:8081/jobs | python -m json.tool
```

Expected: job returns to `RUNNING` status after restart (RocksDB checkpoint on `flink-state` volume restores keyed state; no duplicate rows in `latest_scores` because of PK).

- [ ] **Step 5: Freshness spot-check**

```bash
docker exec stock-postgres psql -U stock -d stock -c \
  "SELECT MAX(updated_at), MAX(ts), NOW() - MAX(updated_at) AS lag FROM latest_scores;"
```

Expected: `lag` < 5 seconds during active ingest.

---

## Task 14: Open a pull request

- [ ] **Step 1: Push the branch**

```bash
git push -u origin feat/flink-anomaly-detection
```

- [ ] **Step 2: Open the PR**

```bash
gh pr create --title "feat: Flink anomaly detection + live leaderboards" --body "$(cat <<'EOF'
## Summary
- Adds a PyFlink DataStream job that reads `intraday-data` and emits two Kafka streams: `scores.intraday` (every bar, all three metrics) and `alerts.intraday` (threshold breaches only).
- New Postgres objects: `alerts` hypertable, `latest_scores` upsert table, three ranked views (`v_top_return_zscore`, `v_top_volume_spike`, `v_top_gap`).
- Two new Python consumers (`alerts`, `scores`) built on the existing `BaseConsumer` pattern.
- Docker-compose additions: `flink-jobmanager`, `flink-taskmanager`, `flink-alerts-job` submitter, `alerts-consumer`, `scores-consumer`.

## Test plan
- [ ] `pytest tests/unit -v` — rules + schema-split unit tests green.
- [ ] `docker compose up -d` — all services healthy; Flink UI shows `intraday-anomalies` RUNNING.
- [ ] `pytest tests/integration/test_flink_e2e.py -v` — synthetic feed end-to-end.
- [ ] Manual: run `python -m services.ingestion.run intraday` for 3+ tickers and confirm all three leaderboard views populate with `updated_at` within seconds.
- [ ] Restart `stock-flink-taskmanager` and verify job recovery from checkpoint.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```

Expected: PR URL printed.

---

## Self-Review

- **Spec coverage:** Each section of `/home/tempa/.claude/plans/dynamic-jumping-starfish.md` maps to a task — schema (1), rules (2), config/sources/sinks (3), detector (4), job (5), image (6), DB upserts (7), schema-split (8), consumer classes (9), CLI wiring (10), compose (11), E2E test (12), verification (13), PR (14).
- **Placeholder scan:** No "TBD"/"TODO"/"implement later". All code blocks contain executable content.
- **Type consistency:** `RULE_GAP`/`RULE_RETURN_ZSCORE`/`RULE_VOLUME_SPIKE` used consistently across `services/alerts/schema.py`, `services/flink_alerts/detector.py`, SQL generator, and tests. Column tuples `ALERT_COLUMNS` / `LATEST_SCORE_COLUMNS` in schema.py match the INSERT placeholders in `services/consumer/db.py` (Task 7) and the tuple order from `split_alert` / `split_score` (Task 8).
- **Ambiguity fixes:** Task 4 flags explicitly that PyFlink requires a generator-style `process_element` and gives the full replacement body — no "similar to Task N" shortcut.

---

## Out of Scope (explicit, carried over from design)

- Notification sinks (Slack / webhook / email).
- Paper-trade / action service.
- Bollinger-band rule (slot cleanly into same `AnomalyDetector` later).
- Online ML inference with joblib models.
- Kubernetes / Argo CD deployment (docker-compose today).
- Live-tick producer to replace yfinance batch snapshot.
