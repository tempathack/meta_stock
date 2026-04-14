"""Abstract Kafka consumer — mirrors :class:`services.ingestion.base.BaseIngestion`.

Lifecycle: ``setup → run → teardown``. ``run`` polls Kafka, buffers parsed
rows, and calls ``flush`` on either a full batch, an idle-timeout, or a
``max_messages`` limit. Offsets commit only after a successful flush;
poison records go to a per-topic DLQ and their offsets are still committed
so the main topic keeps progressing.
"""

from __future__ import annotations

import json
import logging
import signal
import time
from abc import ABC, abstractmethod
from typing import Any, Generic, Sequence, TypeVar

import psycopg
from confluent_kafka import Consumer, KafkaError, Message, Producer

from services.consumer.config import ConsumerConfig
from services.consumer.db import connect

Row = TypeVar("Row")


class BaseConsumer(ABC, Generic[Row]):
    config_cls: type[ConsumerConfig] = ConsumerConfig

    def __init__(self, config: ConsumerConfig | None = None) -> None:
        self.config: ConsumerConfig = config or self.config_cls()  # type: ignore[call-arg]
        self.log = logging.getLogger(f"consumer.{self.config.source_name}")
        self._consumer: Consumer | None = None
        self._dlq: Producer | None = None
        self._conn: psycopg.Connection | None = None
        self._seen = 0
        self._stop = False

    # ---------------------------------------------------------------- lifecycle

    def setup(self) -> None:
        conf: dict[str, Any] = {
            "bootstrap.servers": self.config.kafka_bootstrap_servers,
            "group.id": self.config.kafka_group_id,
            "enable.auto.commit": False,
            "auto.offset.reset": self.config.kafka_auto_offset_reset,
        }
        if self.config.kafka_client_id:
            conf["client.id"] = self.config.kafka_client_id
        self._consumer = Consumer(conf)
        self._consumer.subscribe([self.config.kafka_topic])

        self._dlq = Producer(
            {
                "bootstrap.servers": self.config.kafka_bootstrap_servers,
                "enable.idempotence": True,
                "acks": "all",
            }
        )
        self._conn = connect(self.config.postgres_dsn)

        signal.signal(signal.SIGTERM, self._on_signal)
        signal.signal(signal.SIGINT, self._on_signal)
        self.log.info(
            "consumer_setup_complete",
            extra={
                "topic": self.config.kafka_topic,
                "group": self.config.kafka_group_id,
                "dlq": self.config.dlq_topic,
            },
        )

    def teardown(self) -> None:
        if self._dlq is not None:
            remaining = self._dlq.flush(timeout=15)
            if remaining:
                self.log.warning("dlq_flush_incomplete", extra={"pending": remaining})
        if self._consumer is not None:
            try:
                self._consumer.close()
            except Exception:
                self.log.exception("consumer_close_failed")
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                self.log.exception("db_close_failed")
        self.log.info("consumer_teardown_complete", extra={"seen": self._seen})

    def _on_signal(self, signum: int, _frame: Any) -> None:
        self.log.info("signal_received", extra={"signum": signum})
        self._stop = True

    # ---------------------------------------------------------------- abstract

    @abstractmethod
    def parse(self, payload: dict[str, Any]) -> Row:
        """Map a decoded Kafka value into a DB row tuple."""

    @abstractmethod
    def flush(self, rows: Sequence[Row]) -> int:
        """Persist ``rows`` in a single DB transaction. Must commit on success."""

    # ---------------------------------------------------------------- loop

    def run(self) -> None:
        self.setup()
        buffer: list[tuple[Row, Message]] = []
        last_activity = time.monotonic()
        try:
            while not self._stop:
                msg = self._consumer.poll(self.config.poll_timeout_sec)  # type: ignore[union-attr]
                now = time.monotonic()

                if msg is None:
                    idle = now - last_activity
                    if buffer and idle >= self.config.idle_flush_sec:
                        self._drain(buffer)
                        last_activity = now
                    if (
                        self.config.max_messages is not None
                        and self._seen >= self.config.max_messages
                    ):
                        break
                    if (
                        self.config.exit_on_idle_sec is not None
                        and not buffer
                        and idle >= self.config.exit_on_idle_sec
                    ):
                        self.log.info("exit_on_idle", extra={"idle_sec": idle})
                        break
                    continue

                if msg.error():
                    err = msg.error()
                    if err is not None and err.code() == KafkaError._PARTITION_EOF:
                        continue
                    self.log.error("kafka_error", extra={"error": str(err)})
                    continue

                try:
                    record = json.loads(msg.value())
                    row = self.parse(record)
                    buffer.append((row, msg))
                    self._seen += 1
                except Exception as exc:
                    self.log.exception("parse_failed")
                    self._to_dlq(msg, exc)
                    # commit past the poison message so we don't loop on it
                    self._consumer.commit(message=msg, asynchronous=False)  # type: ignore[union-attr]
                    continue

                last_activity = now

                if len(buffer) >= self.config.batch_size:
                    self._drain(buffer)

                if (
                    self.config.max_messages is not None
                    and self._seen >= self.config.max_messages
                ):
                    break

            if buffer:
                self._drain(buffer)
        finally:
            self.teardown()

    # ---------------------------------------------------------------- helpers

    def _drain(self, buffer: list[tuple[Row, Message]]) -> None:
        if not buffer:
            return
        rows = [r for r, _ in buffer]
        try:
            self.flush(rows)
            last_msg = buffer[-1][1]
            self._consumer.commit(message=last_msg, asynchronous=False)  # type: ignore[union-attr]
        except Exception as exc:
            self.log.exception("flush_failed", extra={"batch_size": len(rows)})
            try:
                self._conn.rollback()  # type: ignore[union-attr]
            except Exception:
                self.log.exception("rollback_failed")
            for _, m in buffer:
                self._to_dlq(m, exc)
            # Advance past the batch so we don't infinite-loop on a poison batch.
            self._consumer.commit(message=buffer[-1][1], asynchronous=False)  # type: ignore[union-attr]
        finally:
            buffer.clear()

    def _to_dlq(self, msg: Message, err: BaseException) -> None:
        if self._dlq is None:
            return
        headers = [
            ("error", str(err).encode()),
            ("source_topic", msg.topic().encode() if msg.topic() else b""),
            ("source_partition", str(msg.partition()).encode()),
            ("source_offset", str(msg.offset()).encode()),
        ]
        self._dlq.produce(
            self.config.dlq_topic,
            key=msg.key(),
            value=msg.value(),
            headers=headers,
        )
        self._dlq.poll(0)
        self.log.warning(
            "dlq_produced",
            extra={
                "dlq": self.config.dlq_topic,
                "error": str(err),
                "offset": msg.offset(),
                "partition": msg.partition(),
            },
        )
