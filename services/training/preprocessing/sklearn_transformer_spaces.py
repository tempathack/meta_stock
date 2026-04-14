"""Per-transformer Optuna search spaces and default kwargs.

Each entry is a ``Callable[(trial, namer), dict]`` returning kwargs to pass
to the transformer constructor. Missing entries → transformer used with
``DEFAULT_TRANSFORMER_KWARGS[name]`` only (no Optuna-sampled sub-params).
"""

from __future__ import annotations

from typing import Any, Callable

Namer = Callable[[str, str], str]


DEFAULT_TRANSFORMER_KWARGS: dict[str, dict[str, Any]] = {
    "PolynomialFeatures": {"include_bias": False},
    "SplineTransformer": {"include_bias": False},
    "PCA": {"random_state": 42},
    "TruncatedSVD": {"random_state": 42},
    "FastICA": {"random_state": 42, "max_iter": 500},
    "KernelPCA": {"random_state": 42},
    "GaussianRandomProjection": {"random_state": 42},
    "QuantileTransformer": {"random_state": 42, "n_quantiles": 100},
    "PowerTransformer": {"standardize": True},
    "KNNImputer": {"n_neighbors": 5},
    "IterativeImputer": {"random_state": 42, "max_iter": 10},
    "RFE": {"n_features_to_select": 0.5},
    "SelectFromModel": {"threshold": "median"},
    "FunctionTransformer": {},
}


def _simple_imputer(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {
        "strategy": trial.suggest_categorical(
            namer(slot, "strategy"), ["mean", "median", "most_frequent"]
        )
    }


def _knn_imputer(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {"n_neighbors": trial.suggest_int(namer(slot, "n_neighbors"), 3, 15)}


def _quantile_transformer(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    return {
        "output_distribution": trial.suggest_categorical(
            namer(slot, "output_distribution"), ["uniform", "normal"]
        ),
        "n_quantiles": trial.suggest_int(namer(slot, "n_quantiles"), 50, 500),
    }


def _power_transformer(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    # Only yeo-johnson: box-cox requires strictly positive input, which our
    # scaled feature matrix (returns, TA indicators) cannot guarantee.
    return {
        "method": trial.suggest_categorical(
            namer(slot, "method"), ["yeo-johnson"]
        )
    }


def _polynomial_features(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    return {
        "degree": trial.suggest_int(namer(slot, "degree"), 2, 3),
        "interaction_only": trial.suggest_categorical(
            namer(slot, "interaction_only"), [True, False]
        ),
    }


def _spline_transformer(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {
        "n_knots": trial.suggest_int(namer(slot, "n_knots"), 3, 10),
        "degree": trial.suggest_int(namer(slot, "degree"), 2, 5),
    }


def _pca(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {
        "n_components": trial.suggest_float(namer(slot, "n_components"), 0.5, 0.99)
    }


def _truncated_svd(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {"n_components": trial.suggest_int(namer(slot, "n_components"), 2, 50)}


def _fast_ica(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {"n_components": trial.suggest_int(namer(slot, "n_components"), 2, 50)}


def _kernel_pca(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {
        "n_components": trial.suggest_int(namer(slot, "n_components"), 2, 50),
        "kernel": trial.suggest_categorical(
            namer(slot, "kernel"), ["rbf", "poly", "cosine", "sigmoid"]
        ),
    }


def _gaussian_rp(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    return {"n_components": trial.suggest_int(namer(slot, "n_components"), 4, 100)}


def _variance_threshold(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    return {"threshold": trial.suggest_float(namer(slot, "threshold"), 0.0, 0.05)}


def _select_k_best(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    from sklearn.feature_selection import f_regression

    return {
        "k": trial.suggest_int(namer(slot, "k"), 5, 50),
        "score_func": f_regression,
    }


def _select_percentile(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    from sklearn.feature_selection import f_regression

    return {
        "percentile": trial.suggest_int(namer(slot, "percentile"), 10, 90),
        "score_func": f_regression,
    }


def _select_from_model(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    from sklearn.linear_model import Lasso

    return {
        "estimator": Lasso(
            alpha=trial.suggest_float(namer(slot, "alpha"), 1e-4, 1e-1, log=True)
        )
    }


def _rfe(trial: Any, slot: str, name: str, namer: Namer) -> dict[str, Any]:
    from sklearn.linear_model import Ridge

    return {
        "estimator": Ridge(),
        "n_features_to_select": trial.suggest_float(
            namer(slot, "n_features_to_select"), 0.2, 0.9
        ),
    }


_SEARCH_SPACES: dict[str, Callable[[Any, str, str, Namer], dict[str, Any]]] = {
    "SimpleImputer": _simple_imputer,
    "KNNImputer": _knn_imputer,
    "QuantileTransformer": _quantile_transformer,
    "PowerTransformer": _power_transformer,
    "PolynomialFeatures": _polynomial_features,
    "SplineTransformer": _spline_transformer,
    "PCA": _pca,
    "TruncatedSVD": _truncated_svd,
    "FastICA": _fast_ica,
    "KernelPCA": _kernel_pca,
    "GaussianRandomProjection": _gaussian_rp,
    "VarianceThreshold": _variance_threshold,
    "SelectKBest": _select_k_best,
    "SelectPercentile": _select_percentile,
    "SelectFromModel": _select_from_model,
    "RFE": _rfe,
}


def sample_transformer_params(
    trial: Any, slot: str, name: str, namer: Namer
) -> dict[str, Any]:
    fn = _SEARCH_SPACES.get(name)
    if fn is None:
        return {}
    return fn(trial, slot, name, namer)
