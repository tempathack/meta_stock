"""FRED observation consumer."""

from __future__ import annotations

from datetime import date
from typing import Any, Sequence

from services.consumer.base import BaseConsumer
from services.consumer.config import FredConsumerConfig
from services.consumer.db import upsert_fred
from services.consumer.schema_split import split_fred


class FredObservationsConsumer(BaseConsumer[tuple[str, date, float | None]]):
    config_cls = FredConsumerConfig

    def parse(self, payload: dict[str, Any]) -> tuple[str, date, float | None]:
        return split_fred(payload)

    def flush(self, rows: Sequence[tuple[str, date, float | None]]) -> int:
        n = upsert_fred(self._conn, rows)  # type: ignore[arg-type]
        self._conn.commit()  # type: ignore[union-attr]
        self.log.info("fred_upserted", extra={"count": n})
        return n
