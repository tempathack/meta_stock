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
