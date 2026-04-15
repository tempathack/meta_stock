#!/usr/bin/env bash
# Demo: run one intraday ingest and print the three Flink anomaly leaderboards.
#
# Requires the docker-compose stack running with the Flink job submitted
# (see tests/README or the PR description). Safe to rerun — upserts are
# idempotent and ranking is always by absolute value.
#
# Usage:
#   ./tests/run_flink_demo.sh                       # default ticker list
#   ./tests/run_flink_demo.sh '["AAPL","TSLA"]'     # override
#
# Env overrides:
#   INTRADAY_PERIOD     — yfinance period (default 5d → 4 session rollovers → gap rule can fire)
#   INTRADAY_INTERVAL   — bar granularity (default 1m)
#   FLINK_DRAIN_SEC     — how long to wait after ingest before querying (default 25)

set -euo pipefail

cd "$(dirname "$0")/.."

TICKERS_JSON="${1:-[\"AAPL\",\"NVDA\",\"TSLA\",\"GME\",\"AMC\",\"PLTR\",\"SMCI\",\"COIN\",\"MSTR\",\"TQQQ\"]}"
PERIOD="${INTRADAY_PERIOD:-5d}"
INTERVAL="${INTRADAY_INTERVAL:-1m}"
WAIT_SEC="${FLINK_DRAIN_SEC:-25}"

echo "==> Checking Flink job status"
STATUS=$(curl -s http://localhost:8081/jobs \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['jobs'][0]['status'] if d['jobs'] else 'NO_JOB')")
if [[ "$STATUS" != "RUNNING" ]]; then
  echo "FATAL: Flink job is '$STATUS' — bring the stack up first:"
  echo "  docker compose -f docker/docker-compose.yml up -d flink-jobmanager flink-taskmanager alerts-consumer scores-consumer"
  echo "  docker compose -f docker/docker-compose.yml up flink-alerts-job"
  exit 1
fi
echo "    job status: RUNNING"

echo "==> Running intraday ingest for $TICKERS_JSON (period=$PERIOD interval=$INTERVAL)"
INTRADAY_TICKERS="$TICKERS_JSON" \
INTRADAY_PERIOD="$PERIOD" \
INTRADAY_INTERVAL="$INTERVAL" \
INTRADAY_KAFKA_BOOTSTRAP_SERVERS="localhost:29099" \
python3 -m services.ingestion.run intraday

echo "==> Waiting ${WAIT_SEC}s for Flink + consumers to drain"
sleep "$WAIT_SEC"

PSQL=(docker exec stock-postgres psql -U stock -d stock -c)

echo
echo "==== Top 15 by |return z-score| (rule: return_zscore) ===="
"${PSQL[@]}" "
  SELECT ticker,
         ts AT TIME ZONE 'UTC'                   AS ts_utc,
         ROUND(value::numeric, 3)                AS z,
         ROUND(abs_value::numeric, 3)            AS abs_z
    FROM v_top_return_zscore
   LIMIT 15;"

echo
echo "==== Top 15 by volume spike ratio (rule: volume_spike) ===="
"${PSQL[@]}" "
  SELECT ticker,
         ts AT TIME ZONE 'UTC'                   AS ts_utc,
         ROUND(value::numeric, 3)                AS ratio
    FROM v_top_volume_spike
   LIMIT 15;"

echo
echo "==== Top 15 by |gap| (rule: gap) ===="
"${PSQL[@]}" "
  SELECT ticker,
         ts AT TIME ZONE 'UTC'                   AS ts_utc,
         ROUND(value::numeric, 4)                AS gap,
         ROUND(abs_value::numeric, 4)            AS abs_gap
    FROM v_top_gap
   LIMIT 15;"

echo
echo "==== Alert counts by rule ===="
"${PSQL[@]}" "SELECT rule, COUNT(*) AS n FROM alerts GROUP BY rule ORDER BY rule;"

echo
echo "==== Latest 10 threshold-breach alerts ===="
"${PSQL[@]}" "
  SELECT ticker,
         ts AT TIME ZONE 'UTC'                   AS ts_utc,
         rule,
         ROUND(value::numeric, 3)                AS value,
         ROUND(threshold::numeric, 3)            AS threshold,
         severity
    FROM alerts
   ORDER BY ts DESC
   LIMIT 10;"
