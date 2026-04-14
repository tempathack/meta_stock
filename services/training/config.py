"""Pydantic training config — single ``TRAINING_`` env-prefixed settings class.

Mirrors the ingestion/consumer ``BaseSettings`` pattern: all knobs land as
flat ``TRAINING_*`` env vars. JSON-encoded strings for list/dict fields match
the ``INTRADAY_TICKERS`` / ``FRED_INDICATORS`` precedent from ``.env.example``.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


TargetKind = Literal["price", "log_return", "pct_return"]
TargetStrategy = Literal["direct", "recursive", "multi_output"]
CvSplitter = Literal["expanding", "sliding", "timeseriessplit"]
ArtifactBackend = Literal["filesystem", "s3"]
PrunerKind = Literal["median", "hyperband", "none"]
OptunaDirection = Literal["minimize", "maximize"]
PredictionLogAnchor = Literal["holdout_tail", "holdout_head", "forecast_future"]


_DEFAULT_AUTOML_SLOTS: list[str] = [
    "imputer",
    "scaler",
    "poly_features",
    "feature_selector",
    "dim_reducer",
    "target_transformer",
]

_DEFAULT_AUTOML_EXCLUDE: dict[str, list[str]] = {
    "imputer": ["IterativeImputer"],
    "dim_reducer": ["KernelPCA"],
}


class TrainingConfig(BaseSettings):
    """Flat ``TRAINING_*`` settings for the batch training service."""

    source_name: str = "training"

    # --- Data window ---
    postgres_dsn: str
    tickers: list[str]
    fred_indicators: list[str] | None = None
    start_date: date | None = None
    end_date: date | None = None
    lookback_days: int = 730

    # --- Target / horizons ---
    horizons: list[int] = Field(default_factory=lambda: [1, 7, 14, 30])
    price_column: str = "adj_close"
    target_kind: TargetKind = "log_return"
    target_strategy: TargetStrategy = "direct"
    pooled: bool = True

    # --- Family/variant gating ---
    include_families: list[str] | None = None
    exclude_families: list[str] = Field(default_factory=list)
    include_variants: dict[str, list[str]] | None = None
    exclude_variants: dict[str, list[str]] = Field(default_factory=dict)

    # --- Fixed sktime preprocessing (non-tuned) ---
    preproc_steps: list[dict] = Field(default_factory=list)

    # --- AutoML sklearn-transformer search (tuned by Optuna) ---
    automl_slots: list[str] = Field(default_factory=lambda: list(_DEFAULT_AUTOML_SLOTS))
    automl_include_transformers: dict[str, list[str]] | None = None
    automl_exclude_transformers: dict[str, list[str]] = Field(
        default_factory=lambda: {k: list(v) for k, v in _DEFAULT_AUTOML_EXCLUDE.items()}
    )

    # --- Cross validation ---
    cv_splitter: CvSplitter = "expanding"
    cv_folds: int = 5
    cv_initial_window: int = 252
    cv_step_length: int = 21
    holdout_days: int = 60

    # --- Optuna ---
    optuna_n_trials: int = 25
    optuna_timeout_sec: int | None = 1800
    optuna_metric: str = "rmse"
    optuna_direction: OptunaDirection = "minimize"
    optuna_storage_url: str = "sqlite:///artifacts/optuna/studies.db"
    optuna_pruner: PrunerKind = "median"

    # --- Artifact persistence ---
    artifact_backend: ArtifactBackend = "filesystem"
    artifact_root: str = "artifacts/models"
    s3_bucket: str | None = None

    # --- Orchestrator knobs ---
    parallelism: int = 1
    write_predictions_after_train: bool = True
    prediction_log_n: int = 5
    prediction_log_anchor: PredictionLogAnchor = "holdout_tail"
    random_seed: int = 42

    model_config = SettingsConfigDict(env_prefix="TRAINING_", extra="ignore")
