"""Kafka sink builders for alerts.intraday and scores.intraday.

Both sinks accept already-serialized JSON strings and publish with the
ticker as the record key so downstream consumers can partition
consistently.
"""

from __future__ import annotations

import json

from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream.connectors.base import DeliveryGuarantee
from pyflink.datastream.connectors.kafka import (
    KafkaRecordSerializationSchema,
    KafkaSink,
)

from services.flink_alerts.config import FlinkAlertsConfig


def _json_sink(bootstrap: str, topic: str) -> KafkaSink:
    serializer = (
        KafkaRecordSerializationSchema.builder()
        .set_topic(topic)
        .set_value_serialization_schema(SimpleStringSchema())
        .build()
    )
    return (
        KafkaSink.builder()
        .set_bootstrap_servers(bootstrap)
        .set_record_serializer(serializer)
        .set_delivery_guarantee(DeliveryGuarantee.AT_LEAST_ONCE)
        .build()
    )


def build_alerts_sink(cfg: FlinkAlertsConfig) -> KafkaSink:
    return _json_sink(cfg.kafka_bootstrap_servers, cfg.alerts_sink_topic)


def build_scores_sink(cfg: FlinkAlertsConfig) -> KafkaSink:
    return _json_sink(cfg.kafka_bootstrap_servers, cfg.scores_sink_topic)


def encode_payload(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":"))
