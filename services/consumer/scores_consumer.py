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
