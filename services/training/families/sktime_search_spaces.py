"""Per-forecaster search spaces for sktime ML and classical families."""

from __future__ import annotations

from typing import Any


def arima_space(trial: Any) -> dict[str, Any]:
    return {
        "order": (
            trial.suggest_int("model__p", 0, 3),
            trial.suggest_int("model__d", 0, 2),
            trial.suggest_int("model__q", 0, 3),
        ),
    }


def auto_arima_space(trial: Any) -> dict[str, Any]:
    return {
        "max_p": trial.suggest_int("model__max_p", 2, 5),
        "max_q": trial.suggest_int("model__max_q", 2, 5),
        "seasonal": trial.suggest_categorical("model__seasonal", [False, True]),
        "suppress_warnings": True,
    }


def ets_space(trial: Any) -> dict[str, Any]:
    return {
        "error": trial.suggest_categorical("model__error", ["add", "mul"]),
        "trend": trial.suggest_categorical("model__trend", [None, "add"]),
    }


def theta_space(trial: Any) -> dict[str, Any]:
    return {"deseasonalize": trial.suggest_categorical("model__deseasonalize", [True, False])}


def naive_space(trial: Any) -> dict[str, Any]:
    return {
        "strategy": trial.suggest_categorical(
            "model__strategy", ["last", "mean", "drift"]
        )
    }


def rocket_space(trial: Any) -> dict[str, Any]:
    return {
        "num_kernels": trial.suggest_int("model__num_kernels", 500, 10000, step=500),
    }


def ts_forest_space(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 50, 300),
        "n_jobs": -1,
    }


def knn_ts_space(trial: Any) -> dict[str, Any]:
    return {
        "n_neighbors": trial.suggest_int("model__n_neighbors", 1, 15),
        "distance": trial.suggest_categorical(
            "model__distance", ["euclidean", "dtw"]
        ),
    }


def reduction_window_space(trial: Any) -> dict[str, Any]:
    return {
        "window_length": trial.suggest_int("model__window_length", 5, 60),
    }
