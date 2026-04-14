"""Concrete ``ModelAdapter`` subclasses normalizing fit/predict across libs.

Every adapter:
 * Accepts params split into ``{"pipeline": {...slots...}, "model": {...}}``
 * Wraps the model in the Optuna-sampled AutoML sklearn pipeline (+ optional
   TransformedTargetRegressor on the target side) when the library supports
   exogenous features.
 * Serializes via joblib/cloudpickle so re-instantiation after process
   restart is reliable.
"""

from __future__ import annotations

import io
import joblib
from typing import Any, Sequence

import numpy as np
import pandas as pd

from services.training.base import ArtifactStore, ModelAdapter
from services.training.preprocessing.sklearn_transformers import (
    PIPELINE_SLOTS,
    build_automl_pipeline,
    build_target_transformer,
    sample_pipeline_search_space,
)


# Set by TrainingOrchestrator before dispatching tasks so adapters can honor
# env-driven slot gating without threading the config through every call.
AUTOML_CONTEXT: dict[str, Any] = {
    "slots": PIPELINE_SLOTS,
    "include": None,
    "exclude": None,
}


def set_automl_context(
    *,
    slots: Any,
    include: Any,
    exclude: Any,
) -> None:
    AUTOML_CONTEXT["slots"] = tuple(slots)
    AUTOML_CONTEXT["include"] = include
    AUTOML_CONTEXT["exclude"] = exclude


# --- Serialization helpers ---


def _joblib_dump(obj: Any) -> bytes:
    buf = io.BytesIO()
    joblib.dump(obj, buf)
    return buf.getvalue()


def _joblib_load(payload: bytes) -> Any:
    return joblib.load(io.BytesIO(payload))


# --- sklearn + boosting shared AutoML base ---


class _AutoMLRegressorAdapter(ModelAdapter):
    """Shared logic for sklearn/boosting: wrap estimator in AutoML pipeline."""

    #: Subclasses set this to the estimator class.
    _estimator_cls: type | None = None
    #: Subclasses set this to the ModelAdapter's search-space lookup.
    _model_search_space: Any = None

    def __init__(self, params: dict[str, Any] | None = None) -> None:
        super().__init__(params)
        self._pipeline: Any | None = None
        self._feature_names: list[str] | None = None

    def _build_estimator(self, model_kwargs: dict[str, Any]) -> Any:
        if self._estimator_cls is None:
            raise RuntimeError(f"{type(self).__name__} missing _estimator_cls")
        return self._estimator_cls(**model_kwargs)

    def fit(self, y: pd.Series, X: pd.DataFrame | None = None) -> None:
        if X is None:
            raise ValueError(f"{type(self).__name__} requires exogenous X")
        params = self.params or {}
        pipeline_sample = params.get("pipeline", {})
        slot_choices = pipeline_sample.get("slot_choices", {})
        slot_params = pipeline_sample.get("slot_params", {})
        model_kwargs = params.get("model", {})

        estimator = self._build_estimator(model_kwargs)
        target_tf_name = slot_choices.get("target_transformer")
        target_tf = build_target_transformer(
            target_tf_name, slot_params.get("target_transformer")
        )
        if target_tf is not None:
            from sklearn.compose import TransformedTargetRegressor

            estimator = TransformedTargetRegressor(
                regressor=estimator, transformer=target_tf
            )

        self._pipeline = build_automl_pipeline(
            slot_choices=slot_choices,
            slot_params=slot_params,
            model_step=estimator,
            slots=PIPELINE_SLOTS,
        )
        self._feature_names = list(X.columns)
        self._pipeline.fit(X.values, np.asarray(y))

    def predict(
        self, X: pd.DataFrame | None, *, fh: Sequence[int] | None = None
    ) -> pd.Series:
        if X is None or self._pipeline is None:
            raise RuntimeError("adapter not fitted or X missing")
        preds = self._pipeline.predict(X.values)
        return pd.Series(preds, index=X.index, name=f"{self.family}.{self.variant}")

    def serialize(self, store: ArtifactStore, uri_prefix: str) -> str:
        uri = f"{uri_prefix}/model.joblib"
        store.put(uri, _joblib_dump(self._pipeline))
        return uri

    @classmethod
    def deserialize(cls, store: ArtifactStore, uri: str) -> "ModelAdapter":
        inst = cls()
        inst._pipeline = _joblib_load(store.get(uri))
        return inst

    def search_space(self, trial: Any) -> dict[str, Any]:
        slot_choices, slot_params = sample_pipeline_search_space(
            trial,
            slots=AUTOML_CONTEXT["slots"],
            include=AUTOML_CONTEXT["include"],
            exclude=AUTOML_CONTEXT["exclude"],
            namer=lambda slot, key: f"pipeline__{slot}__{key}",
        )
        model_kwargs: dict[str, Any] = {}
        if self._model_search_space is not None:
            model_kwargs = self._model_search_space(trial)
        return {
            "pipeline": {
                "slot_choices": slot_choices,
                "slot_params": slot_params,
            },
            "model": model_kwargs,
        }


# --- sktime native adapter base ---


def _to_sktime_y(y: pd.Series) -> pd.DataFrame | pd.Series:
    """Reshape a (ticker, ts)-indexed Series into a format sktime accepts.

    sktime forecasters reject Series with arbitrary MultiIndex names; for the
    pooled case we expose it as a DataFrame (``pd-multiindex``-style), and for
    the single-series case we strip to a plain DatetimeIndex / RangeIndex.
    """
    if not isinstance(y, pd.Series):
        return y
    if isinstance(y.index, pd.MultiIndex):
        return y.to_frame(name="y").sort_index()
    if isinstance(y.index, (pd.DatetimeIndex, pd.PeriodIndex, pd.RangeIndex)):
        return y
    return pd.Series(y.to_numpy(), index=pd.RangeIndex(len(y)), name=y.name)


def _to_sktime_X(X: pd.DataFrame | None) -> pd.DataFrame | None:
    if X is None:
        return None
    if isinstance(X.index, pd.MultiIndex):
        return X.sort_index()
    return X


class _SktimeForecasterAdapter(ModelAdapter):
    _forecaster_cls: type | None = None
    _model_search_space: Any = None

    def __init__(self, params: dict[str, Any] | None = None) -> None:
        super().__init__(params)
        self._forecaster: Any | None = None

    def _build_forecaster(self, model_kwargs: dict[str, Any]) -> Any:
        if self._forecaster_cls is None:
            raise RuntimeError(f"{type(self).__name__} missing _forecaster_cls")
        return self._forecaster_cls(**model_kwargs)

    def fit(self, y: pd.Series, X: pd.DataFrame | None = None) -> None:
        model_kwargs = (self.params or {}).get("model", {})
        self._forecaster = self._build_forecaster(model_kwargs)
        kwargs: dict[str, Any] = {}
        if X is not None and self.supports_exogenous():
            kwargs["X"] = _to_sktime_X(X)
        self._forecaster.fit(_to_sktime_y(y), **kwargs)

    def predict(
        self, X: pd.DataFrame | None, *, fh: Sequence[int] | None = None
    ) -> pd.Series:
        if self._forecaster is None:
            raise RuntimeError("adapter not fitted")
        kwargs: dict[str, Any] = {}
        if fh is not None:
            kwargs["fh"] = list(fh)
        if X is not None and self.supports_exogenous():
            kwargs["X"] = _to_sktime_X(X)
        preds = self._forecaster.predict(**kwargs)
        if isinstance(preds, pd.DataFrame):
            preds = preds.iloc[:, 0]
        return preds

    def serialize(self, store: ArtifactStore, uri_prefix: str) -> str:
        import cloudpickle

        uri = f"{uri_prefix}/forecaster.pkl"
        store.put(uri, cloudpickle.dumps(self._forecaster))
        return uri

    @classmethod
    def deserialize(cls, store: ArtifactStore, uri: str) -> "ModelAdapter":
        import cloudpickle

        inst = cls()
        inst._forecaster = cloudpickle.loads(store.get(uri))
        return inst

    def search_space(self, trial: Any) -> dict[str, Any]:
        model_kwargs: dict[str, Any] = {}
        if self._model_search_space is not None:
            model_kwargs = self._model_search_space(trial)
        return {"pipeline": {"slot_choices": {}, "slot_params": {}}, "model": model_kwargs}
