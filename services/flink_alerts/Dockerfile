# syntax=docker/dockerfile:1.6
FROM apache/flink:1.20-scala_2.12-java17

ARG FLINK_KAFKA_CONNECTOR_VERSION=3.2.0-1.19

USER root

# Python runtime for PyFlink
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-pip python3-venv \
  && ln -sf /usr/bin/python3 /usr/bin/python \
  && rm -rf /var/lib/apt/lists/*

# Virtualenv for PyFlink (avoids PEP 668 "externally-managed-environment" on Debian 12)
ENV VIRTUAL_ENV=/opt/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# Kafka connector JAR into Flink's classpath
RUN curl -fSL -o /opt/flink/lib/flink-sql-connector-kafka-${FLINK_KAFKA_CONNECTOR_VERSION}.jar \
      https://repo.maven.apache.org/maven2/org/apache/flink/flink-sql-connector-kafka/${FLINK_KAFKA_CONNECTOR_VERSION}/flink-sql-connector-kafka-${FLINK_KAFKA_CONNECTOR_VERSION}.jar

WORKDIR /opt/job
COPY services/flink_alerts/requirements.txt /opt/job/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
  && pip install --no-cache-dir -r /opt/job/requirements.txt

# Copy our source (compose build context = repo root)
COPY services /opt/job/services
ENV PYTHONPATH=/opt/job

# Pre-create the checkpoint directory with the right owner so the named
# volume mount inherits these permissions on first attach.
RUN mkdir -p /tmp/flink-checkpoints \
 && chown -R flink:flink /tmp/flink-checkpoints

USER flink
