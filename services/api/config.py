"""Typed settings for the GraphQL API service.

Mirrors the Pydantic-BaseSettings pattern used by every other service
(ingestion, consumer, training) — one env prefix, strict typing, no defaults
for anything secret or environment-specific.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class APIConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="API_", env_file=".env", extra="ignore")

    host: str = "0.0.0.0"
    port: int = 8080

    postgres_dsn: str
    db_pool_min: int = 5
    db_pool_max: int = 20
    db_statement_timeout_sec: int = 60

    kafka_bootstrap_servers: str
    kafka_group_id: str = "api-live-subscriptions"
    intraday_topic: str = "intraday-data"
    alerts_topic: str = "alerts.intraday"
    scores_topic: str = "scores.intraday"
    kafka_subscriber_queue_size: int = 256

    max_page_size: int = 1000
    log_level: str = "INFO"
    graphiql: bool = True
