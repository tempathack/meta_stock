"""In-process Kafka fan-out for GraphQL subscriptions.

A single :class:`aiokafka.AIOKafkaConsumer` subscribes to the three hot topics
(intraday-data, alerts.intraday, scores.intraday). Each message is decoded
once, then pushed to every subscriber queue whose ``(topic, predicate)`` pair
accepts it. Subscribers are registered by GraphQL subscription resolvers and
deregistered when the WebSocket closes.

Subscriptions are strictly live-tail — ``auto_offset_reset='latest'`` and
``enable_auto_commit=True`` with a dedicated consumer group. Historical data
is served by Postgres queries, not by replaying Kafka.
"""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable

from aiokafka import AIOKafkaConsumer

from services.api.config import APIConfig

log = logging.getLogger(__name__)

Predicate = Callable[[dict[str, Any]], bool]


@dataclass
class _Subscriber:
    topic: str
    predicate: Predicate
    queue: asyncio.Queue[dict[str, Any]]
    dropped: int = 0


@dataclass
class KafkaBus:
    cfg: APIConfig
    _consumer: AIOKafkaConsumer | None = None
    _task: asyncio.Task[None] | None = None
    _subscribers: list[_Subscriber] = field(default_factory=list)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def start(self) -> None:
        topics = (self.cfg.intraday_topic, self.cfg.alerts_topic, self.cfg.scores_topic)
        self._consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=self.cfg.kafka_bootstrap_servers,
            group_id=self.cfg.kafka_group_id,
            enable_auto_commit=True,
            auto_offset_reset="latest",
            value_deserializer=lambda b: json.loads(b.decode("utf-8")) if b else None,
        )
        await self._consumer.start()
        self._task = asyncio.create_task(self._run(), name="kafka-bus")
        log.info("kafka_bus_started", extra={"topics": list(topics)})

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
        log.info("kafka_bus_stopped")

    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def _run(self) -> None:
        assert self._consumer is not None
        async for msg in self._consumer:
            payload = msg.value
            if not isinstance(payload, dict):
                continue
            topic = msg.topic
            async with self._lock:
                subs = [s for s in self._subscribers if s.topic == topic]
            for sub in subs:
                try:
                    if not sub.predicate(payload):
                        continue
                except Exception:
                    log.exception("subscriber_predicate_error", extra={"topic": topic})
                    continue
                try:
                    sub.queue.put_nowait(payload)
                except asyncio.QueueFull:
                    sub.dropped += 1

    @asynccontextmanager
    async def _register(self, topic: str, predicate: Predicate) -> AsyncIterator[_Subscriber]:
        sub = _Subscriber(
            topic=topic,
            predicate=predicate,
            queue=asyncio.Queue(maxsize=self.cfg.kafka_subscriber_queue_size),
        )
        async with self._lock:
            self._subscribers.append(sub)
        try:
            yield sub
        finally:
            async with self._lock:
                try:
                    self._subscribers.remove(sub)
                except ValueError:
                    pass

    async def subscribe(
        self, topic: str, predicate: Predicate | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield matching messages from ``topic`` until the consumer disconnects."""
        pred: Predicate = predicate or (lambda _m: True)
        async with self._register(topic, pred) as sub:
            while True:
                msg = await sub.queue.get()
                yield msg
