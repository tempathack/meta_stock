"""Bar consumers — intraday and historical."""

from __future__ import annotations

from typing import Any, Sequence

from services.consumer.base import BaseConsumer
from services.consumer.config import HistoricalConsumerConfig, IntradayConsumerConfig
from services.consumer.db import upsert_bars
from services.consumer.schema_split import split_bar


class IntradayBarsConsumer(BaseConsumer[tuple]):
    config_cls = IntradayConsumerConfig
    ts_field: str = "Datetime"
    table: str = "intraday_bars"

    def parse(self, payload: dict[str, Any]) -> tuple:
        return split_bar(payload, self.ts_field)

    def flush(self, rows: Sequence[tuple]) -> int:
        n = upsert_bars(self._conn, self.table, rows)  # type: ignore[arg-type]
        self._conn.commit()  # type: ignore[union-attr]
        self.log.info("bars_upserted", extra={"table": self.table, "count": n})
        return n


class HistoricalBarsConsumer(IntradayBarsConsumer):
    config_cls = HistoricalConsumerConfig
    ts_field = "Date"
    table = "historical_bars"
