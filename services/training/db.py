"""Postgres write helpers for the training service.

Single source of truth for the SQL against ``trained_models``,
``training_runs``, ``training_run_models``, ``predictions``,
``feature_schemas`` and ``model_prediction_log``. Follows the same
``psycopg.sql.Identifier`` + ``executemany`` pattern as
``services/consumer/db.py``.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any, Iterable, Sequence

import psycopg
from psycopg import sql

from services.training.base import PredictionLogEntry, PredictionRow
from services.training.schema import (
    TABLE_FEATURE_SCHEMAS,
    TABLE_MODEL_PREDICTION_LOG,
    TABLE_PREDICTIONS,
    TABLE_TRAINED_MODELS,
    TABLE_TRAINING_RUN_MODELS,
    TABLE_TRAINING_RUNS,
    TRAINED_MODEL_COLUMNS,
    TRAINED_MODEL_PK_COLUMNS,
)


def connect(dsn: str) -> psycopg.Connection:
    conn = psycopg.connect(dsn, autocommit=False)
    with conn.cursor() as cur:
        cur.execute("SET statement_timeout = '300s'")
    conn.commit()
    return conn


def _build_trained_models_upsert() -> sql.Composed:
    cols = [sql.Identifier(c) for c in TRAINED_MODEL_COLUMNS]
    placeholders = sql.SQL(", ").join([sql.SQL("%s")] * len(TRAINED_MODEL_COLUMNS))
    update_cols = [
        c
        for c in TRAINED_MODEL_COLUMNS
        if c
        not in (
            "family",
            "variant",
            "ticker",
            "horizon",
            "feature_schema_hash",
            "train_end",
            "model_id",
        )
    ]
    update_clause = sql.SQL(", ").join(
        sql.SQL("{c}=EXCLUDED.{c}").format(c=sql.Identifier(c)) for c in update_cols
    )
    return sql.SQL(
        "INSERT INTO {table} ({cols}) VALUES ({vals}) "
        "ON CONFLICT ON CONSTRAINT uq_trained_models_natural DO UPDATE SET "
        "{upd}, trained_at=now(), superseded_at=NULL"
    ).format(
        table=sql.Identifier(TABLE_TRAINED_MODELS),
        cols=sql.SQL(", ").join(cols),
        vals=placeholders,
        upd=update_clause,
    )


_TRAINED_MODELS_UPSERT = _build_trained_models_upsert()


_LOOKUP_TRAINED_MODEL_ID = sql.SQL(
    "SELECT model_id FROM {table} WHERE {where}"
).format(
    table=sql.Identifier(TABLE_TRAINED_MODELS),
    where=sql.SQL(" AND ").join(
        sql.SQL("{c}=%s").format(c=sql.Identifier(c))
        for c in TRAINED_MODEL_PK_COLUMNS
    ),
)


def lookup_trained_model_id(
    conn: psycopg.Connection,
    *,
    family: str,
    variant: str,
    ticker: str,
    horizon: int,
    feature_schema_hash: str,
    train_end: date,
) -> str | None:
    """Return existing model_id for this natural key, or None."""
    with conn.cursor() as cur:
        cur.execute(
            _LOOKUP_TRAINED_MODEL_ID,
            (family, variant, ticker, horizon, feature_schema_hash, train_end),
        )
        row = cur.fetchone()
    return row[0] if row else None


def upsert_trained_model(
    conn: psycopg.Connection,
    *,
    model_id: str,
    family: str,
    variant: str,
    ticker: str,
    horizon: int,
    target_kind: str,
    target_strategy: str,
    price_column: str,
    feature_schema_hash: str,
    artifact_uri: str,
    artifact_backend: str,
    optuna_study_name: str,
    optuna_storage_url: str,
    best_params: dict[str, Any],
    metrics: dict[str, float],
    cv_folds: int,
    n_trials: int,
    train_start: date,
    train_end: date,
    holdout_start: date,
    holdout_end: date,
) -> None:
    row = (
        model_id,
        family,
        variant,
        ticker,
        horizon,
        target_kind,
        target_strategy,
        price_column,
        feature_schema_hash,
        artifact_uri,
        artifact_backend,
        optuna_study_name,
        optuna_storage_url,
        json.dumps(best_params, default=str),
        json.dumps(metrics, default=str),
        cv_folds,
        n_trials,
        train_start,
        train_end,
        holdout_start,
        holdout_end,
    )
    with conn.cursor() as cur:
        cur.execute(_TRAINED_MODELS_UPSERT, row)


_INSERT_TRAINING_RUN = sql.SQL(
    "INSERT INTO {table} (run_id, status, config_snapshot, tickers, families, horizons) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
).format(table=sql.Identifier(TABLE_TRAINING_RUNS))

_FINISH_TRAINING_RUN = sql.SQL(
    "UPDATE {table} SET finished_at=now(), status=%s, n_models_trained=%s, error=%s "
    "WHERE run_id=%s"
).format(table=sql.Identifier(TABLE_TRAINING_RUNS))


def insert_training_run(
    conn: psycopg.Connection,
    *,
    run_id: str,
    status: str,
    config_snapshot: dict[str, Any],
    tickers: Sequence[str],
    families: Sequence[str],
    horizons: Sequence[int],
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            _INSERT_TRAINING_RUN,
            (
                run_id,
                status,
                json.dumps(config_snapshot, default=str),
                list(tickers),
                list(families),
                list(horizons),
            ),
        )


def finish_training_run(
    conn: psycopg.Connection,
    *,
    run_id: str,
    status: str,
    n_models: int,
    error: str | None,
) -> None:
    with conn.cursor() as cur:
        cur.execute(_FINISH_TRAINING_RUN, (status, n_models, error, run_id))


_LINK_RUN_MODEL = sql.SQL(
    "INSERT INTO {table} (run_id, model_id) VALUES (%s, %s) ON CONFLICT DO NOTHING"
).format(table=sql.Identifier(TABLE_TRAINING_RUN_MODELS))


def link_run_model(
    conn: psycopg.Connection, *, run_id: str, model_id: str
) -> None:
    with conn.cursor() as cur:
        cur.execute(_LINK_RUN_MODEL, (run_id, model_id))


_INSERT_PREDICTION = sql.SQL(
    "INSERT INTO {table} (model_id, ticker, origin_ts, target_ts, horizon, y_pred, y_true) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s) "
    "ON CONFLICT (model_id, ticker, origin_ts, horizon) DO UPDATE SET "
    "y_pred=EXCLUDED.y_pred, y_true=EXCLUDED.y_true, predicted_at=now()"
).format(table=sql.Identifier(TABLE_PREDICTIONS))


def upsert_predictions(
    conn: psycopg.Connection, rows: Iterable[PredictionRow]
) -> int:
    data = [
        (r.model_id, r.ticker, r.origin_ts, r.target_ts, r.horizon, r.y_pred, r.y_true)
        for r in rows
    ]
    if not data:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_INSERT_PREDICTION, data)
    return len(data)


_INSERT_PREDICTION_LOG = sql.SQL(
    "INSERT INTO {table} "
    "(model_id, ticker, horizon, step_index, origin_ts, target_ts, y_pred, y_true) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
    "ON CONFLICT (model_id, ticker, horizon, step_index) DO UPDATE SET "
    "y_pred=EXCLUDED.y_pred, y_true=EXCLUDED.y_true, "
    "origin_ts=EXCLUDED.origin_ts, target_ts=EXCLUDED.target_ts, logged_at=now()"
).format(table=sql.Identifier(TABLE_MODEL_PREDICTION_LOG))


def upsert_prediction_log(
    conn: psycopg.Connection, rows: Iterable[PredictionLogEntry]
) -> int:
    data = [
        (
            r.model_id,
            r.ticker,
            r.horizon,
            r.step_index,
            r.origin_ts,
            r.target_ts,
            r.y_pred,
            r.y_true,
        )
        for r in rows
    ]
    if not data:
        return 0
    with conn.cursor() as cur:
        cur.executemany(_INSERT_PREDICTION_LOG, data)
    return len(data)


_UPSERT_FEATURE_SCHEMA = sql.SQL(
    "INSERT INTO {table} (feature_schema_hash, columns) VALUES (%s, %s) "
    "ON CONFLICT (feature_schema_hash) DO NOTHING"
).format(table=sql.Identifier(TABLE_FEATURE_SCHEMAS))


def upsert_feature_schema(
    conn: psycopg.Connection, *, feature_schema_hash: str, columns: Sequence[str]
) -> None:
    with conn.cursor() as cur:
        cur.execute(_UPSERT_FEATURE_SCHEMA, (feature_schema_hash, list(columns)))


def list_trained_models(
    conn: psycopg.Connection,
    *,
    ticker: str | None = None,
    family: str | None = None,
) -> list[dict[str, Any]]:
    base = (
        "SELECT model_id, family, variant, ticker, horizon, metrics, trained_at "
        "FROM trained_models WHERE superseded_at IS NULL"
    )
    params: list[Any] = []
    if ticker:
        base += " AND ticker=%s"
        params.append(ticker)
    if family:
        base += " AND family=%s"
        params.append(family)
    base += " ORDER BY trained_at DESC LIMIT 200"
    with conn.cursor() as cur:
        cur.execute(base, params)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
    return [dict(zip(cols, r)) for r in rows]
