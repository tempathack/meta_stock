"""Entrypoint for the PyFlink anomaly job.

Submitted inside the Flink container via:
    flink run -py /opt/job/services/flink_alerts/job.py
"""

from __future__ import annotations

import json
import logging

from pyflink.common import Types
from pyflink.datastream import StreamExecutionEnvironment

from services.common.logging import configure_json_logging
from services.flink_alerts.config import FlinkAlertsConfig
from services.flink_alerts.detector import KIND_ALERT, KIND_SCORE, AnomalyDetector
from services.flink_alerts.sinks import build_alerts_sink, build_scores_sink
from services.flink_alerts.sources import build_source

log = logging.getLogger("flink_alerts.job")


def _extract_ticker(value: str) -> str:
    # Fast-path: only parse enough to route; full parse happens in detector.
    try:
        return str(json.loads(value).get("ticker", "__unknown__"))
    except (json.JSONDecodeError, AttributeError):
        return "__unknown__"


def main() -> None:
    configure_json_logging()
    cfg = FlinkAlertsConfig()
    log.info("flink_job_start", extra=cfg.model_dump())

    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(cfg.parallelism)
    env.enable_checkpointing(cfg.checkpoint_interval_ms)

    source_stream = build_source(env, cfg)
    keyed = source_stream.key_by(_extract_ticker, key_type=Types.STRING())
    tagged = keyed.process(
        AnomalyDetector(cfg),
        output_type=Types.TUPLE([Types.STRING(), Types.STRING()]),
    )

    scores = (
        tagged.filter(lambda t: t[0] == KIND_SCORE)
        .map(lambda t: t[1], output_type=Types.STRING())
    )
    alerts = (
        tagged.filter(lambda t: t[0] == KIND_ALERT)
        .map(lambda t: t[1], output_type=Types.STRING())
    )

    scores.sink_to(build_scores_sink(cfg)).name("scores-sink")
    alerts.sink_to(build_alerts_sink(cfg)).name("alerts-sink")

    env.execute("intraday-anomalies")


if __name__ == "__main__":
    main()
