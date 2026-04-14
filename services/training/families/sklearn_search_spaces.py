"""Per-estimator Optuna search spaces for the sklearn family.

Missing keys → adapter uses library defaults with no Optuna-tuned params.
"""

from __future__ import annotations

from typing import Any, Callable


def _ridge(trial: Any) -> dict[str, Any]:
    return {
        "alpha": trial.suggest_float("model__alpha", 1e-4, 1e2, log=True),
        "fit_intercept": trial.suggest_categorical("model__fit_intercept", [True, False]),
    }


def _lasso(trial: Any) -> dict[str, Any]:
    return {
        "alpha": trial.suggest_float("model__alpha", 1e-5, 1e1, log=True),
        "max_iter": 5000,
    }


def _elastic_net(trial: Any) -> dict[str, Any]:
    return {
        "alpha": trial.suggest_float("model__alpha", 1e-5, 1e1, log=True),
        "l1_ratio": trial.suggest_float("model__l1_ratio", 0.0, 1.0),
        "max_iter": 5000,
    }


def _linear_regression(trial: Any) -> dict[str, Any]:
    return {"fit_intercept": trial.suggest_categorical("model__fit_intercept", [True, False])}


def _huber(trial: Any) -> dict[str, Any]:
    return {
        "epsilon": trial.suggest_float("model__epsilon", 1.1, 3.0),
        "alpha": trial.suggest_float("model__alpha", 1e-5, 1e-1, log=True),
    }


def _kneighbors(trial: Any) -> dict[str, Any]:
    return {
        "n_neighbors": trial.suggest_int("model__n_neighbors", 3, 50),
        "weights": trial.suggest_categorical("model__weights", ["uniform", "distance"]),
        "p": trial.suggest_int("model__p", 1, 2),
    }


def _decision_tree(trial: Any) -> dict[str, Any]:
    return {
        "max_depth": trial.suggest_int("model__max_depth", 3, 20),
        "min_samples_split": trial.suggest_int("model__min_samples_split", 2, 20),
        "min_samples_leaf": trial.suggest_int("model__min_samples_leaf", 1, 10),
    }


def _random_forest(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 100, 800),
        "max_depth": trial.suggest_int("model__max_depth", 3, 30),
        "max_features": trial.suggest_categorical(
            "model__max_features", ["sqrt", "log2", 1.0]
        ),
        "n_jobs": -1,
    }


def _extra_trees(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 100, 800),
        "max_depth": trial.suggest_int("model__max_depth", 3, 30),
        "n_jobs": -1,
    }


def _gradient_boosting(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 100, 600),
        "max_depth": trial.suggest_int("model__max_depth", 2, 8),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 0.3, log=True),
        "subsample": trial.suggest_float("model__subsample", 0.5, 1.0),
    }


def _hist_gbr(trial: Any) -> dict[str, Any]:
    return {
        "max_iter": trial.suggest_int("model__max_iter", 100, 600),
        "max_depth": trial.suggest_int("model__max_depth", 3, 10),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 0.3, log=True),
        "l2_regularization": trial.suggest_float("model__l2_regularization", 0.0, 1.0),
    }


def _adaboost(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 50, 500),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 1.0, log=True),
    }


def _bagging(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 10, 200),
        "max_samples": trial.suggest_float("model__max_samples", 0.5, 1.0),
        "max_features": trial.suggest_float("model__max_features", 0.5, 1.0),
        "n_jobs": -1,
    }


def _svr(trial: Any) -> dict[str, Any]:
    return {
        "C": trial.suggest_float("model__C", 1e-2, 1e2, log=True),
        "epsilon": trial.suggest_float("model__epsilon", 1e-3, 1.0, log=True),
        "kernel": trial.suggest_categorical("model__kernel", ["rbf", "linear", "poly"]),
    }


def _linear_svr(trial: Any) -> dict[str, Any]:
    return {
        "C": trial.suggest_float("model__C", 1e-2, 1e2, log=True),
        "epsilon": trial.suggest_float("model__epsilon", 1e-3, 1.0, log=True),
        "max_iter": 5000,
    }


def _mlp(trial: Any) -> dict[str, Any]:
    n_layers = trial.suggest_int("model__n_layers", 1, 3)
    hidden = tuple(
        trial.suggest_int(f"model__units_l{i}", 16, 256) for i in range(n_layers)
    )
    return {
        "hidden_layer_sizes": hidden,
        "alpha": trial.suggest_float("model__alpha", 1e-6, 1e-2, log=True),
        "learning_rate_init": trial.suggest_float(
            "model__learning_rate_init", 1e-4, 1e-2, log=True
        ),
        "max_iter": 500,
    }


def _par(trial: Any) -> dict[str, Any]:
    return {
        "C": trial.suggest_float("model__C", 1e-3, 1e1, log=True),
        "max_iter": 2000,
    }


def _bayesian_ridge(trial: Any) -> dict[str, Any]:
    return {
        "alpha_1": trial.suggest_float("model__alpha_1", 1e-8, 1e-4, log=True),
        "alpha_2": trial.suggest_float("model__alpha_2", 1e-8, 1e-4, log=True),
    }


SEARCH_SPACES: dict[str, Callable[[Any], dict[str, Any]]] = {
    "Ridge": _ridge,
    "Lasso": _lasso,
    "ElasticNet": _elastic_net,
    "LinearRegression": _linear_regression,
    "HuberRegressor": _huber,
    "KNeighborsRegressor": _kneighbors,
    "DecisionTreeRegressor": _decision_tree,
    "RandomForestRegressor": _random_forest,
    "ExtraTreesRegressor": _extra_trees,
    "GradientBoostingRegressor": _gradient_boosting,
    "HistGradientBoostingRegressor": _hist_gbr,
    "AdaBoostRegressor": _adaboost,
    "BaggingRegressor": _bagging,
    "SVR": _svr,
    "LinearSVR": _linear_svr,
    "MLPRegressor": _mlp,
    "PassiveAggressiveRegressor": _par,
    "BayesianRidge": _bayesian_ridge,
}
