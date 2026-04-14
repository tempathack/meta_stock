#!/usr/bin/env bash
# End-to-end smoke: compose up → ingest → consume → verify.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  if [[ -f .env.example ]]; then
    echo "[smoke] .env missing; using .env.example"
    set -a; source .env.example; set +a
  else
    echo "[smoke] no .env or .env.example found" >&2
    exit 1
  fi
else
  set -a; source .env; set +a
fi

export PYTHONPATH="${ROOT}:${PYTHONPATH:-}"

COMPOSE="docker compose -f docker/docker-compose.yml"

echo "[smoke] bringing up postgres + kafka"
$COMPOSE up -d postgres kafka

echo "[smoke] waiting for health"
for svc in postgres kafka; do
  cid="$($COMPOSE ps -q "$svc")"
  if [[ -z "$cid" ]]; then
    echo "[smoke] no container id for $svc" >&2
    exit 1
  fi
  for i in $(seq 1 60); do
    status="$(docker inspect --format '{{.State.Health.Status}}' "$cid" 2>/dev/null || echo unknown)"
    if [[ "$status" == "healthy" ]]; then
      echo "[smoke] $svc healthy"
      break
    fi
    if [[ "$i" == "60" ]]; then
      echo "[smoke] $svc never became healthy (last status: $status)" >&2
      $COMPOSE logs --tail 50 "$svc" >&2 || true
      exit 1
    fi
    sleep 2
  done
done

echo "[smoke] publishing"
python -m services.ingestion.run historical
python -m services.ingestion.run fred
set +e
python -m services.ingestion.run intraday
intraday_rc=$?
set -e
if [[ $intraday_rc -ne 0 ]]; then
  echo "[smoke] intraday ingestion exited $intraday_rc (non-fatal on weekends)"
fi

echo "[smoke] consuming"
python -m services.consumer.run historical
python -m services.consumer.run fred
python -m services.consumer.run intraday

echo "[smoke] verifying"
psql "$POSTGRES_DSN" -v ON_ERROR_STOP=1 -f scripts/verify_rows.sql

echo "[smoke] OK"
