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
    gap_critical_threshold_pct: float = 0.05

    model_config = SettingsConfigDict(env_prefix="FLINK_ALERTS_", extra="ignore")
