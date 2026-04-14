"""sklearn transformers auto-enumerated into AutoML pipeline slots.

Each slot is a role in the preprocessing pipeline (imputer, scaler, …). When
Optuna runs, every slot picks one transformer (or "passthrough"). New sklearn
transformers become eligible automatically when the library is upgraded —
only the denylist / allowlist gate membership.

Per-transformer sub-hyperparameters (PCA.n_components, PolynomialFeatures.degree,
RFE.n_features_to_select, …) live in :mod:`sklearn_transformer_spaces`.
"""

from __future__ import annotations

from typing import Any, Callable, Sequence

from sklearn.base import TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.utils.discovery import all_estimators


# --- Slot definitions (ordered applies left-to-right before the model) ---
PIPELINE_SLOTS: tuple[str, ...] = (
    "imputer",
    "scaler",
    "poly_features",
    "feature_selector",
    "dim_reducer",
    "target_transformer",
)


_SLOT_MEMBERS: dict[str, tuple[str, ...]] = {
    "imputer": (
        "SimpleImputer",
        "KNNImputer",
        "IterativeImputer",
    ),
    "scaler": (
        "StandardScaler",
        "MinMaxScaler",
        "RobustScaler",
        "MaxAbsScaler",
        "QuantileTransformer",
        "PowerTransformer",
        "Normalizer",
    ),
    "poly_features": (
        "PolynomialFeatures",
        "SplineTransformer",
    ),
    "feature_selector": (
        "VarianceThreshold",
        "SelectKBest",
        "SelectPercentile",
        "SelectFromModel",
        "RFE",
    ),
    "dim_reducer": (
        "PCA",
        "TruncatedSVD",
        "FastICA",
        "KernelPCA",
        "GaussianRandomProjection",
    ),
    "target_transformer": (
        "PowerTransformer",
        "QuantileTransformer",
        "FunctionTransformer",
    ),
}

PASSTHROUGH: str = "passthrough"


def _all_transformer_classes() -> dict[str, type]:
    """Discovered sklearn transformer classes keyed by name."""
    # ``IterativeImputer`` lives behind an experimental gate; enable it before enumerating.
    try:
        import sklearn.experimental.enable_iterative_imputer  # noqa: F401
    except Exception:
        pass
    return {name: cls for name, cls in all_estimators(type_filter="transformer")}


def enabled_transformers_for_slot(
    slot: str,
    include: dict[str, Sequence[str]] | None,
    exclude: dict[str, Sequence[str]] | None,
) -> list[str]:
    members = list(_SLOT_MEMBERS.get(slot, ()))
    discovered = _all_transformer_classes()
    available = [m for m in members if m in discovered]
    if include and slot in include:
        allow = set(include[slot])
        available = [m for m in available if m in allow]
    if exclude and slot in exclude:
        deny = set(exclude[slot])
        available = [m for m in available if m not in deny]
    return available + [PASSTHROUGH]


def _instantiate(slot: str, name: str, sub_params: dict[str, Any] | None) -> Any:
    from services.training.preprocessing.sklearn_transformer_spaces import (
        DEFAULT_TRANSFORMER_KWARGS,
    )

    classes = _all_transformer_classes()
    cls = classes[name]
    kwargs = dict(DEFAULT_TRANSFORMER_KWARGS.get(name, {}))
    kwargs.update(sub_params or {})
    return cls(**kwargs)


def build_automl_pipeline(
    slot_choices: dict[str, str],
    slot_params: dict[str, dict[str, Any]],
    *,
    model_step: Any,
    slots: Sequence[str] = PIPELINE_SLOTS,
) -> Any:
    """Assemble a sklearn ``Pipeline`` from Optuna-sampled slot choices.

    Parameters
    ----------
    slot_choices :
        Mapping slot-name → transformer class name or "passthrough".
    slot_params :
        Mapping slot-name → kwargs for that slot's transformer.
    model_step :
        The estimator placed at the end of the pipeline (sklearn regressor,
        boosting adapter internal estimator, etc.).
    slots :
        Ordering of slots to honor. Defaults to :data:`PIPELINE_SLOTS`.
    """
    steps: list[tuple[str, Any]] = []
    for slot in slots:
        if slot == "target_transformer":
            # Handled by caller via TransformedTargetRegressor — not a pipeline step.
            continue
        name = slot_choices.get(slot, PASSTHROUGH)
        if name == PASSTHROUGH:
            continue
        step = _instantiate(slot, name, slot_params.get(slot))
        if not isinstance(step, TransformerMixin):
            raise TypeError(f"{name} is not a sklearn TransformerMixin")
        steps.append((slot, step))
    steps.append(("model", model_step))
    return Pipeline(steps)


def build_target_transformer(
    name: str | None, sub_params: dict[str, Any] | None
) -> Any | None:
    """Return the sklearn transformer for ``TransformedTargetRegressor``."""
    if not name or name == PASSTHROUGH:
        return None
    return _instantiate("target_transformer", name, sub_params)


def sample_pipeline_search_space(
    trial: Any,
    *,
    slots: Sequence[str],
    include: dict[str, Sequence[str]] | None,
    exclude: dict[str, Sequence[str]] | None,
    namer: Callable[[str, str], str] = lambda slot, key: f"{slot}__{key}",
) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    """Draw an Optuna sample for every enabled slot.

    Returns ``(slot_choices, slot_params)`` ready for
    :func:`build_automl_pipeline` + :func:`build_target_transformer`.
    """
    from services.training.preprocessing.sklearn_transformer_spaces import (
        sample_transformer_params,
    )

    slot_choices: dict[str, str] = {}
    slot_params: dict[str, dict[str, Any]] = {}
    for slot in slots:
        options = enabled_transformers_for_slot(slot, include, exclude)
        if not options:
            slot_choices[slot] = PASSTHROUGH
            slot_params[slot] = {}
            continue
        chosen = trial.suggest_categorical(namer(slot, "choice"), options)
        slot_choices[slot] = chosen
        if chosen == PASSTHROUGH:
            slot_params[slot] = {}
        else:
            # Namespace sub-params by the chosen transformer so distinct
            # transformers never share a param name with incompatible
            # distributions (Optuna hard-fails on that).
            scoped_namer = lambda s, k, _c=chosen: namer(s, f"{_c}__{k}")
            slot_params[slot] = sample_transformer_params(
                trial, slot, chosen, scoped_namer
            )
    return slot_choices, slot_params
