"""Pydantic consumer configs — one per Kafka topic.

Mirrors the ``IngestionConfig`` pattern: env-prefix per topic, no hardcoded
secrets. Defaults pin the Kafka topic and consumer group so the ``*_CONSUMER_``
env vars only need to set infra (bootstrap, DSN) and runtime knobs.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class ConsumerConfig(BaseSettings):
    source_name: str
    kafka_bootstrap_servers: str
    kafka_topic: str
    kafka_group_id: str
    kafka_dlq_topic: str | None = None
    kafka_auto_offset_reset: str = "earliest"
    kafka_client_id: str | None = None
    postgres_dsn: str
    batch_size: int = 500
    poll_timeout_sec: float = 1.0
    idle_flush_sec: float = 5.0
    max_messages: int | None = None
    exit_on_idle_sec: float | None = None

    model_config = SettingsConfigDict(env_prefix="CONSUMER_", extra="ignore")

    @property
    def dlq_topic(self) -> str:
        return self.kafka_dlq_topic or f"{self.kafka_topic}.dlq"


class IntradayConsumerConfig(ConsumerConfig):
    source_name: str = "intraday_consumer"
    kafka_topic: str = "intraday-data"
    kafka_group_id: str = "intraday-consumer"

    model_config = SettingsConfigDict(env_prefix="INTRADAY_CONSUMER_", extra="ignore")


class HistoricalConsumerConfig(ConsumerConfig):
    source_name: str = "historical_consumer"
    kafka_topic: str = "historical-data"
    kafka_group_id: str = "historical-consumer"

    model_config = SettingsConfigDict(env_prefix="HISTORICAL_CONSUMER_", extra="ignore")


class FredConsumerConfig(ConsumerConfig):
    source_name: str = "fred_consumer"
    kafka_topic: str = "fred-data"
    kafka_group_id: str = "fred-consumer"

    model_config = SettingsConfigDict(env_prefix="FRED_CONSUMER_", extra="ignore")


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
