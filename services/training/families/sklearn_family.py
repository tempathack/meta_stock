"""Auto-enumerated sklearn regressor family.

Uses ``sklearn.utils.discovery.all_estimators(type_filter="regressor")`` and
denylists slow/broken / meta-estimators. Each discovered class becomes a
``SklearnRegressorAdapter`` subclass with the estimator class and search-space
callable bound as class attributes.
"""

from __future__ import annotations

from typing import Any

from sklearn.utils.discovery import all_estimators

from services.training.families.adapters import _AutoMLRegressorAdapter
from services.training.families.base import FamilyRegistry
from services.training.families.sklearn_search_spaces import SEARCH_SPACES


# Estimators we actively skip — either abstract bases, meta-wrappers that
# require another estimator instance, quadratic-memory kernels, or
# classification-only discovered as "regressor".
_DENYLIST: frozenset[str] = frozenset(
    {
        # Meta / wrapper estimators — require a base_estimator and expose no
        # flat constructor space.
        "RegressorChain",
        "MultiOutputRegressor",
        "StackingRegressor",
        "VotingRegressor",
        "TransformedTargetRegressor",
        "IsotonicRegression",
        # Slow / quadratic or cubic memory on our n.
        "GaussianProcessRegressor",
        "KernelRidge",
        "PLSCanonical",
        "CCA",
        # Require special training loops we don't wire up yet.
        "RANSACRegressor",
        "QuantileRegressor",
        "NuSVR",
        # n_samples must exceed n_features for IC selection; our feature
        # width (~80+ TA columns) outstrips typical training windows. Re-
        # enable if/when feature selection is added to the pipeline.
        "LassoLarsIC",
    }
)


# Variants whose target must be strictly positive (Poisson / Gamma / Tweedie
# losses). Orchestrator skips these when target_kind admits non-positive
# values (``log_return``, ``pct_return``).
_POSITIVE_Y_ONLY: frozenset[str] = frozenset(
    {
        "PoissonRegressor",
        "GammaRegressor",
        "TweedieRegressor",
    }
)


def _make_adapter(class_name: str, estimator_cls: type) -> type[_AutoMLRegressorAdapter]:
    search_fn = SEARCH_SPACES.get(class_name)
    ns: dict[str, Any] = {
        "_estimator_cls": estimator_cls,
        "_model_search_space": staticmethod(search_fn) if search_fn else None,
        "requires_positive_y": class_name in _POSITIVE_Y_ONLY,
    }
    return type(f"SklearnAdapter_{class_name}", (_AutoMLRegressorAdapter,), ns)


@FamilyRegistry.register_family("sklearn", requires=("scikit-learn",))
def discover() -> None:
    for name, cls in all_estimators(type_filter="regressor"):
        if name in _DENYLIST:
            continue
        adapter_cls = _make_adapter(name, cls)
        FamilyRegistry.register_variant("sklearn", name)(adapter_cls)
