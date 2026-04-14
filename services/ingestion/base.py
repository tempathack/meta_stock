"""Meta ingestion base class.

Every concrete ingestion (intraday prices, historical prices, fundamentals, news, …)
subclasses ``BaseIngestion`` and implements ``fetch`` and ``ingest``. The lifecycle
``setup → fetch → transform → ingest → teardown`` is orchestrated by ``run``.

All ingestions publish to Kafka — direct-to-DB writes are not allowed from this layer.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Generic, Iterable, TypeVar

from confluent_kafka import Producer
from pydantic_settings import BaseSettings, SettingsConfigDict

Raw = TypeVar("Raw")
Ready = TypeVar("Ready")


class IngestionConfig(BaseSettings):
    """Typed, env-driven config for an ingestion.

    Subclass and add ingestion-specific fields (API keys, symbols, intervals, …).
    Env prefix defaults to ``INGESTION_`` — override ``env_prefix`` in subclasses
    to namespace per ingestion (e.g. ``INTRADAY_``).
    """

    source_name: str
    kafka_bootstrap_servers: str
    kafka_topic: str
    kafka_client_id: str | None = None

    model_config = SettingsConfigDict(env_prefix="INGESTION_", extra="ignore")


class BaseIngestion(ABC, Generic[Raw, Ready]):
    """Abstract meta ingestion.

    Subclasses implement :meth:`fetch` and :meth:`ingest`. The default
    :meth:`transform` is a pass-through; mix in :class:`PreprocessingMixin`
    to run a configurable list of preprocessing steps between fetch and ingest.
    """

    #: Config class to instantiate when one isn't passed to ``__init__``.
    config_cls: type[IngestionConfig] = IngestionConfig

    def __init__(self, config: IngestionConfig | None = None) -> None:
        self.config: IngestionConfig = config or self.config_cls()  # type: ignore[call-arg]
        self.log = logging.getLogger(f"ingestion.{self.config.source_name}")
        self._producer: Producer | None = None

    # ------------------------------------------------------------------ lifecycle

    def setup(self) -> None:
        """Open Kafka producer. Override to add source-specific setup
        (HTTP clients, auth handshakes) and call ``super().setup()``."""
        producer_conf: dict[str, Any] = {
            "bootstrap.servers": self.config.kafka_bootstrap_servers,
            "enable.idempotence": True,
            "acks": "all",
        }
        if self.config.kafka_client_id:
            producer_conf["client.id"] = self.config.kafka_client_id
        self._producer = Producer(producer_conf)
        self.log.info("setup_complete", extra={"topic": self.config.kafka_topic})

    def teardown(self) -> None:
        """Flush and close the Kafka producer."""
        if self._producer is not None:
            remaining = self._producer.flush(timeout=30)
            if remaining:
                self.log.warning("producer_flush_incomplete", extra={"pending": remaining})
        self.log.info("teardown_complete")

    # ------------------------------------------------------------------ abstract

    @abstractmethod
    def fetch(self) -> Raw:
        """Download raw data from the external source. Must not touch Kafka."""

    @abstractmethod
    def ingest(self, payload: Ready) -> None:
        """Publish ``payload`` to Kafka. Use :meth:`publish` for single records."""

    # ------------------------------------------------------------------ hooks

    def transform(self, raw: Raw) -> Ready:
        """Pass-through by default. Override for simple transforms, or mix in
        :class:`PreprocessingMixin` for a configurable step pipeline."""
        return raw  # type: ignore[return-value]

    # ------------------------------------------------------------------ helpers

    def publish(self, records: Iterable[dict[str, Any]], *, key_field: str | None = None) -> int:
        """Serialize and produce an iterable of dict records to the configured topic.

        Returns the number of records queued. Subclasses may bypass this and call
        ``self._producer.produce`` directly for custom serialization.
        """
        if self._producer is None:
            raise RuntimeError("setup() must run before publish()")
        count = 0
        for record in records:
            key = str(record[key_field]).encode() if key_field else None
            self._producer.produce(
                self.config.kafka_topic,
                key=key,
                value=json.dumps(record, default=str).encode(),
            )
            self._producer.poll(0)
            count += 1
        return count

    # ------------------------------------------------------------------ entrypoint

    def run(self) -> None:
        """Orchestrate the full lifecycle. CronJobs and API handlers call this."""
        self.setup()
        try:
            self.log.info("fetch_start")
            raw = self.fetch()
            self.log.info("fetch_complete")
            ready = self.transform(raw)
            self.log.info("ingest_start")
            self.ingest(ready)
            self.log.info("ingest_complete")
        finally:
            self.teardown()
