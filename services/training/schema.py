"""Canonical table/column names for the training service.

This module is the single source of truth for the Postgres DDL used by the
training pipeline. ``scripts/gen_training_schema.py`` reads from here to emit
``docker/postgres/init/002_training_schema.sql``. Any in-code SQL that touches
these tables should import names from here rather than string-repeating them.
"""

from __future__ import annotations

from typing import Final

TABLE_TRAINED_MODELS: Final = "trained_models"
TABLE_TRAINING_RUNS: Final = "training_runs"
TABLE_TRAINING_RUN_MODELS: Final = "training_run_models"
TABLE_PREDICTIONS: Final = "predictions"
TABLE_FEATURE_SCHEMAS: Final = "feature_schemas"
TABLE_MODEL_PREDICTION_LOG: Final = "model_prediction_log"

POOLED_TICKER_SENTINEL: Final = "__pooled__"

# Ordered column tuples (used for INSERT column lists and executemany tuples).
TRAINED_MODEL_COLUMNS: Final = (
    "model_id",
    "family",
    "variant",
    "ticker",
    "horizon",
    "target_kind",
    "target_strategy",
    "price_column",
    "feature_schema_hash",
    "artifact_uri",
    "artifact_backend",
    "optuna_study_name",
    "optuna_storage_url",
    "best_params",
    "metrics",
    "cv_folds",
    "n_trials",
    "train_start",
    "train_end",
    "holdout_start",
    "holdout_end",
)

TRAINED_MODEL_PK_COLUMNS: Final = (
    "family",
    "variant",
    "ticker",
    "horizon",
    "feature_schema_hash",
    "train_end",
)

TRAINING_RUN_COLUMNS: Final = (
    "run_id",
    "status",
    "config_snapshot",
    "tickers",
    "families",
    "horizons",
)

PREDICTION_COLUMNS: Final = (
    "model_id",
    "ticker",
    "origin_ts",
    "target_ts",
    "horizon",
    "y_pred",
    "y_true",
)

PREDICTION_LOG_COLUMNS: Final = (
    "model_id",
    "ticker",
    "horizon",
    "step_index",
    "origin_ts",
    "target_ts",
    "y_pred",
    "y_true",
)
