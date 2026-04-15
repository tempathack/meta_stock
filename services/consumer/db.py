"""psycopg3 helpers — connection factory and batch upsert primitives.

All INSERT SQL is composed from the canonical column list in
``services.common.ta_columns`` via ``psycopg.sql.Identifier`` so we don't hand-
write 80+ column names anywhere except the DDL generator.
"""

from __future__ import annotations

from typing import Sequence

import psycopg
from psycopg import sql

from services.common.ta_columns import BAR_ROW_COLUMNS

_ALLOWED_BAR_TABLES = frozenset({"intraday_bars", "historical_bars"})


def connect(dsn: str) -> psycopg.Connection:
    conn = psycopg.connect(dsn, autocommit=False)
    with conn.cursor() as cur:
        cur.execute("SET statement_timeout = '60s'")
    conn.commit()
    return conn


def _build_bars_upsert(table: str) -> sql.Composed:
    if table not in _ALLOWED_BAR_TABLES:
        raise ValueError(f"table must be one of {_ALLOWED_BAR_TABLES}, got {table!r}")
    cols = [sql.Identifier(c) for c in BAR_ROW_COLUMNS]
    placeholders = sql.SQL(", ").join([sql.SQL("%s")] * len(BAR_ROW_COLUMNS))
    update_cols = [c for c in BAR_ROW_COLUMNS if c not in ("ticker", "ts")]
    update_clause = sql.SQL(", ").join(
        sql.SQL("{c}=EXCLUDED.{c}").format(c=sql.Identifier(c)) for c in update_cols
    )
    return sql.SQL(
        "INSERT INTO {table} ({cols}) VALUES ({vals}) "
        "ON CONFLICT (ticker, ts) DO UPDATE SET {upd}, ingested_at=now()"
    ).format(
        table=sql.Identifier(table),
        cols=sql.SQL(", ").join(cols),
        vals=placeholders,
        upd=update_clause,
    )


_FRED_UPSERT = sql.SQL(
    "INSERT INTO fred_observations (indicator, obs_date, value) "
    "VALUES (%s, %s, %s) "
    "ON CONFLICT (indicator, obs_date) DO UPDATE SET "
    "value=EXCLUDED.value, ingested_at=now()"
)


def upsert_bars(
    conn: psycopg.Connection,
    table: str,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    stmt = _build_bars_upsert(table)
    with conn.cursor() as cur:
        cur.executemany(stmt, rows)
    return len(rows)


def upsert_fred(
    conn: psycopg.Connection,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_FRED_UPSERT, rows)
    return len(rows)


_ALERTS_UPSERT = sql.SQL(
    "INSERT INTO alerts (ticker, ts, rule, value, threshold, severity, context) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb) "
    "ON CONFLICT (ticker, ts, rule) DO UPDATE SET "
    "value=EXCLUDED.value, threshold=EXCLUDED.threshold, "
    "severity=EXCLUDED.severity, context=EXCLUDED.context, created_at=now()"
)

_LATEST_SCORES_UPSERT = sql.SQL(
    "INSERT INTO latest_scores (ticker, rule, ts, value, abs_value, context) "
    "VALUES (%s, %s, %s, %s, %s, %s::jsonb) "
    "ON CONFLICT (ticker, rule) DO UPDATE SET "
    "ts=EXCLUDED.ts, value=EXCLUDED.value, abs_value=EXCLUDED.abs_value, "
    "context=EXCLUDED.context, updated_at=now() "
    "WHERE EXCLUDED.ts >= latest_scores.ts"
)


def upsert_alerts(
    conn: psycopg.Connection,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_ALERTS_UPSERT, rows)
    return len(rows)


def upsert_latest_scores(
    conn: psycopg.Connection,
    rows: Sequence[tuple],
) -> int:
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_LATEST_SCORES_UPSERT, rows)
    return len(rows)
