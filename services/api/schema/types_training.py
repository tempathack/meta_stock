"""GraphQL types for the training registry and prediction tables."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import strawberry

from services.api.schema.scalars import JSON, coerce_jsonb


@strawberry.type
class TrainedModel:
    model_id: str
    family: str
    variant: str
    ticker: str
    horizon: int
    target_kind: str
    target_strategy: str
    price_column: str
    feature_schema_hash: str
    artifact_uri: str
    artifact_backend: str
    optuna_study_name: str
    optuna_storage_url: str
    best_params: JSON  # type: ignore[valid-type]
    metrics: JSON  # type: ignore[valid-type]
    cv_folds: int
    n_trials: int
    train_start: date
    train_end: date
    holdout_start: date
    holdout_end: date
    trained_at: datetime
    superseded_at: datetime | None

    @classmethod
    def from_row(cls, row: Any) -> "TrainedModel":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            model_id=getter("model_id"),
            family=getter("family"),
            variant=getter("variant"),
            ticker=getter("ticker"),
            horizon=getter("horizon"),
            target_kind=getter("target_kind"),
            target_strategy=getter("target_strategy"),
            price_column=getter("price_column"),
            feature_schema_hash=getter("feature_schema_hash"),
            artifact_uri=getter("artifact_uri"),
            artifact_backend=getter("artifact_backend"),
            optuna_study_name=getter("optuna_study_name"),
            optuna_storage_url=getter("optuna_storage_url"),
            best_params=coerce_jsonb(getter("best_params")),
            metrics=coerce_jsonb(getter("metrics")),
            cv_folds=getter("cv_folds"),
            n_trials=getter("n_trials"),
            train_start=getter("train_start"),
            train_end=getter("train_end"),
            holdout_start=getter("holdout_start"),
            holdout_end=getter("holdout_end"),
            trained_at=getter("trained_at"),
            superseded_at=getter("superseded_at"),
        )


@strawberry.type
class TrainingRun:
    run_id: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    config_snapshot: JSON  # type: ignore[valid-type]
    tickers: list[str]
    families: list[str]
    horizons: list[int]
    n_models_trained: int
    error: str | None

    @classmethod
    def from_row(cls, row: Any) -> "TrainingRun":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            run_id=getter("run_id"),
            started_at=getter("started_at"),
            finished_at=getter("finished_at"),
            status=getter("status"),
            config_snapshot=coerce_jsonb(getter("config_snapshot")),
            tickers=list(getter("tickers") or []),
            families=list(getter("families") or []),
            horizons=list(getter("horizons") or []),
            n_models_trained=getter("n_models_trained"),
            error=getter("error"),
        )


@strawberry.type
class Prediction:
    model_id: str
    ticker: str
    origin_ts: datetime
    target_ts: datetime
    horizon: int
    y_pred: float
    y_true: float | None
    predicted_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "Prediction":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            model_id=getter("model_id"),
            ticker=getter("ticker"),
            origin_ts=getter("origin_ts"),
            target_ts=getter("target_ts"),
            horizon=getter("horizon"),
            y_pred=getter("y_pred"),
            y_true=getter("y_true"),
            predicted_at=getter("predicted_at"),
        )


@strawberry.type
class ModelPredictionLogEntry:
    model_id: str
    ticker: str
    horizon: int
    step_index: int
    origin_ts: datetime
    target_ts: datetime
    y_pred: float
    y_true: float | None
    residual: float | None
    logged_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "ModelPredictionLogEntry":
        getter = (lambda k: row.get(k)) if isinstance(row, dict) else (lambda k: row[k])
        return cls(
            model_id=getter("model_id"),
            ticker=getter("ticker"),
            horizon=getter("horizon"),
            step_index=getter("step_index"),
            origin_ts=getter("origin_ts"),
            target_ts=getter("target_ts"),
            y_pred=getter("y_pred"),
            y_true=getter("y_true"),
            residual=getter("residual"),
            logged_at=getter("logged_at"),
        )
