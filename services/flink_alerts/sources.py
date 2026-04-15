"""Kafka source builder for the intraday-data topic.

Deserializes messages as UTF-8 strings; parsing to JSON happens inside
the ``AnomalyDetector`` so malformed messages can be logged and skipped
without tearing down the pipeline.
"""

from __future__ import annotations

from pyflink.common import WatermarkStrategy
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import DataStream, StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import KafkaOffsetsInitializer, KafkaSource

from services.flink_alerts.config import FlinkAlertsConfig


def build_source(
    env: StreamExecutionEnvironment,
    cfg: FlinkAlertsConfig,
) -> DataStream:
    source = (
        KafkaSource.builder()
        .set_bootstrap_servers(cfg.kafka_bootstrap_servers)
        .set_topics(cfg.source_topic)
        .set_group_id(cfg.consumer_group)
        .set_starting_offsets(KafkaOffsetsInitializer.latest())
        .set_value_only_deserializer(SimpleStringSchema())
        .build()
    )
    return env.from_source(
        source=source,
        watermark_strategy=WatermarkStrategy.no_watermarks(),
        source_name="intraday-data-source",
    )
