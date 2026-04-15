"""Canonical table/view names for the alerts + scores subsystem.

Single source of truth for the Postgres DDL used by the Flink anomaly
pipeline. ``scripts/gen_alerts_schema.py`` reads from here and writes
``docker/postgres/init/003_alerts_schema.sql``. In-code SQL must import
names from here rather than string-repeating them.
"""

from __future__ import annotations

from typing import Final

TABLE_ALERTS: Final = "alerts"
TABLE_LATEST_SCORES: Final = "latest_scores"

VIEW_TOP_RETURN_ZSCORE: Final = "v_top_return_zscore"
VIEW_TOP_VOLUME_SPIKE: Final = "v_top_volume_spike"
VIEW_TOP_GAP: Final = "v_top_gap"

RULE_RETURN_ZSCORE: Final = "return_zscore"
RULE_VOLUME_SPIKE: Final = "volume_spike"
RULE_GAP: Final = "gap"

RULES: Final = (RULE_RETURN_ZSCORE, RULE_VOLUME_SPIKE, RULE_GAP)

ALERT_COLUMNS: Final = (
    "ticker", "ts", "rule", "value", "threshold", "severity", "context",
)

LATEST_SCORE_COLUMNS: Final = (
    "ticker", "rule", "ts", "value", "abs_value", "context",
)
