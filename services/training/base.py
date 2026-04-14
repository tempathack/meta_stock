"""Abstract interfaces and dataclasses for the training service.

This is the contract every concrete component implements. No third-party
imports beyond pandas/numpy — family-specific code lives in
``services/training/families/``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, ClassVar, Literal, Sequence

import pandas as pd


TargetKindLit = Literal["price", "log_return", "pct_return"]


@dataclass(frozen=True)
class DatasetSpec:
    tickers: tuple[str, ...]
    start: date
    end: date
    feature_columns: tuple[str, ...]
    target_kind: TargetKindLit
    price_column: str


@dataclass(frozen=True)
class HorizonSpec:
    h: int
    target_column: str

    @classmethod
    def for_horizon(cls, h: int) -> "HorizonSpec":
        return cls(h=h, target_column=f"target_h{h}")


@dataclass(frozen=True)
class TrainingTask:
    tickers: tuple[str, ...]
    pooled: bool
    family: str
    variant: str
    horizon: HorizonSpec
    cv_folds: int
    n_trials: int
    timeout_sec: int | None
    feature_schema_hash: str
    target_kind: TargetKindLit
    target_strategy: str
    price_column: str
    train_start: date
    train_end: date
    holdout_start: date
    holdout_end: date

    @property
    def ticker_key(self) -> str:
        """Return the ticker identity for artifact paths / DB rows."""
        from services.training.schema import POOLED_TICKER_SENTINEL

        return POOLED_TICKER_SENTINEL if self.pooled else self.tickers[0]


@dataclass(frozen=True)
class TrainingResult:
    model_id: str
    task: TrainingTask
    metrics: dict[str, float]
    best_params: dict[str, Any]
    artifact_uri: str
    artifact_backend: str
    optuna_study_name: str
    optuna_storage_url: str
    trained_at: datetime


@dataclass
class PredictionRow:
    model_id: str
    ticker: str
    origin_ts: datetime
    target_ts: datetime
    horizon: int
    y_pred: float
    y_true: float | None


@dataclass
class PredictionLogEntry:
    model_id: str
    ticker: str
    horizon: int
    step_index: int
    origin_ts: datetime
    target_ts: datetime
    y_pred: float
    y_true: float | None


# ---------- Interfaces ----------


class DataLoader(ABC):
    @abstractmethod
    def load_bars(
        self, tickers: Sequence[str], start: date, end: date
    ) -> pd.DataFrame: ...

    @abstractmethod
    def load_fred(
        self,
        indicators: Sequence[str] | None,
        start: date,
        end: date,
    ) -> pd.DataFrame: ...


class FeatureBuilder(ABC):
    @abstractmethod
    def build(self, bars: pd.DataFrame, fred: pd.DataFrame) -> pd.DataFrame: ...


class TargetGenerator(ABC):
    kind: ClassVar[str]

    @abstractmethod
    def make(
        self,
        features: pd.DataFrame,
        horizons: Sequence[int],
        target_kind: TargetKindLit,
        price_column: str,
    ) -> tuple[pd.DataFrame, list[HorizonSpec]]: ...


class ArtifactStore(ABC):
    backend: ClassVar[str]

    @abstractmethod
    def put(self, uri: str, payload: bytes) -> None: ...

    @abstractmethod
    def get(self, uri: str) -> bytes: ...

    @abstractmethod
    def exists(self, uri: str) -> bool: ...

    @abstractmethod
    def uri_for(
        self,
        family: str,
        ticker_or_pooled: str,
        model_id: str,
        horizon: int,
        filename: str,
    ) -> str: ...


class ModelAdapter(ABC):
    """Normalized fit/predict/search_space across all model libraries.

    Every adapter exposes sktime-style ``fit(y, X)`` / ``predict(X, fh)`` so
    orchestrator/tuning code is family-agnostic. sklearn/boosting adapters
    map these to their native ``fit(X, y)`` internally.
    """

    family: ClassVar[str] = ""
    variant: ClassVar[str] = ""
    # Variants whose loss is only defined for strictly positive targets
    # (Poisson, Gamma, Tweedie). Orchestrator skips these when the
    # configured target_kind can produce non-positive values.
    requires_positive_y: ClassVar[bool] = False

    def __init__(self, params: dict[str, Any] | None = None) -> None:
        self.params: dict[str, Any] = dict(params or {})

    @abstractmethod
    def fit(self, y: pd.Series, X: pd.DataFrame | None = None) -> None: ...

    @abstractmethod
    def predict(
        self,
        X: pd.DataFrame | None,
        *,
        fh: Sequence[int] | None = None,
    ) -> pd.Series: ...

    @abstractmethod
    def search_space(self, trial: "Any") -> dict[str, Any]:
        """Return the Optuna-sampled hyperparameter dict for this adapter."""

    @abstractmethod
    def serialize(self, store: ArtifactStore, uri_prefix: str) -> str: ...

    @classmethod
    @abstractmethod
    def deserialize(cls, store: ArtifactStore, uri: str) -> "ModelAdapter": ...

    def supports_exogenous(self) -> bool:
        return True


class HyperparameterSearcher(ABC):
    @abstractmethod
    def search(
        self,
        adapter_cls: type[ModelAdapter],
        y: pd.Series,
        X: pd.DataFrame | None,
        splitter: Any,
        *,
        n_trials: int,
        timeout_sec: int | None,
        metric: str,
        direction: str,
        study_name: str,
    ) -> tuple[dict[str, Any], Any]: ...


class Evaluator(ABC):
    @abstractmethod
    def evaluate(
        self,
        adapter: ModelAdapter,
        y_holdout: pd.Series,
        X_holdout: pd.DataFrame | None,
        metrics: Sequence[str],
    ) -> dict[str, float]: ...
