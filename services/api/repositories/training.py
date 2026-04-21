"""Read queries for the training registry and prediction tables."""

from __future__ import annotations

from datetime import datetime

import asyncpg

from services.api.db import fetch, fetchrow


async def list_trained_models(
    pool: asyncpg.Pool,
    ticker: str | None,
    family: str | None,
    variant: str | None,
    horizon: int | None,
    active_only: bool,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    clauses: list[str] = []
    args: list = []

    if ticker:
        args.append(ticker)
        clauses.append(f"ticker = ${len(args)}")
    if family:
        args.append(family)
        clauses.append(f"family = ${len(args)}")
    if variant:
        args.append(variant)
        clauses.append(f"variant = ${len(args)}")
    if horizon is not None:
        args.append(horizon)
        clauses.append(f"horizon = ${len(args)}")
    if active_only:
        clauses.append("superseded_at IS NULL")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT model_id, family, variant, ticker, horizon, target_kind, "
        "target_strategy, price_column, feature_schema_hash, artifact_uri, "
        "artifact_backend, optuna_study_name, optuna_storage_url, best_params, "
        "metrics, cv_folds, n_trials, train_start, train_end, holdout_start, "
        "holdout_end, trained_at, superseded_at "
        f"FROM trained_models {where} "
        "ORDER BY trained_at DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def get_trained_model(
    pool: asyncpg.Pool, model_id: str
) -> asyncpg.Record | None:
    sql = (
        "SELECT model_id, family, variant, ticker, horizon, target_kind, "
        "target_strategy, price_column, feature_schema_hash, artifact_uri, "
        "artifact_backend, optuna_study_name, optuna_storage_url, best_params, "
        "metrics, cv_folds, n_trials, train_start, train_end, holdout_start, "
        "holdout_end, trained_at, superseded_at "
        "FROM trained_models WHERE model_id = $1"
    )
    return await fetchrow(pool, sql, model_id)


async def list_training_runs(
    pool: asyncpg.Pool,
    status: str | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    clauses: list[str] = []
    args: list = []

    if status:
        args.append(status)
        clauses.append(f"status = ${len(args)}")
    if frm is not None:
        args.append(frm)
        clauses.append(f"started_at >= ${len(args)}")
    if to is not None:
        args.append(to)
        clauses.append(f"started_at <= ${len(args)}")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT run_id, started_at, finished_at, status, config_snapshot, "
        "tickers, families, horizons, n_models_trained, error "
        f"FROM training_runs {where} "
        "ORDER BY started_at DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def list_predictions(
    pool: asyncpg.Pool,
    model_id: str | None,
    ticker: str | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    clauses: list[str] = []
    args: list = []

    if model_id:
        args.append(model_id)
        clauses.append(f"model_id = ${len(args)}")
    if ticker:
        args.append(ticker)
        clauses.append(f"ticker = ${len(args)}")
    if frm is not None:
        args.append(frm)
        clauses.append(f"target_ts >= ${len(args)}")
    if to is not None:
        args.append(to)
        clauses.append(f"target_ts <= ${len(args)}")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT model_id, ticker, origin_ts, target_ts, horizon, y_pred, "
        "y_true, predicted_at "
        f"FROM predictions {where} "
        "ORDER BY target_ts DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def list_model_prediction_log(
    pool: asyncpg.Pool,
    model_id: str | None,
    ticker: str | None,
    horizon: int | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    clauses: list[str] = []
    args: list = []

    if model_id:
        args.append(model_id)
        clauses.append(f"model_id = ${len(args)}")
    if ticker:
        args.append(ticker)
        clauses.append(f"ticker = ${len(args)}")
    if horizon is not None:
        args.append(horizon)
        clauses.append(f"horizon = ${len(args)}")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT model_id, ticker, horizon, step_index, origin_ts, target_ts, "
        "y_pred, y_true, residual, logged_at "
        f"FROM model_prediction_log {where} "
        "ORDER BY step_index ASC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)
