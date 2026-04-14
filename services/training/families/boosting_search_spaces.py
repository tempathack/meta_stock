"""Per-library search spaces for xgboost / lightgbm / catboost."""

from __future__ import annotations

from typing import Any


def xgb_space(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 200, 1500),
        "max_depth": trial.suggest_int("model__max_depth", 3, 10),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 0.3, log=True),
        "subsample": trial.suggest_float("model__subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("model__colsample_bytree", 0.5, 1.0),
        "reg_alpha": trial.suggest_float("model__reg_alpha", 1e-8, 1.0, log=True),
        "reg_lambda": trial.suggest_float("model__reg_lambda", 1e-8, 1.0, log=True),
        "tree_method": "hist",
        "n_jobs": -1,
    }


def lgbm_space(trial: Any) -> dict[str, Any]:
    return {
        "n_estimators": trial.suggest_int("model__n_estimators", 200, 2000),
        "num_leaves": trial.suggest_int("model__num_leaves", 15, 255),
        "max_depth": trial.suggest_int("model__max_depth", -1, 12),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 0.3, log=True),
        "subsample": trial.suggest_float("model__subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("model__colsample_bytree", 0.5, 1.0),
        "reg_alpha": trial.suggest_float("model__reg_alpha", 1e-8, 1.0, log=True),
        "reg_lambda": trial.suggest_float("model__reg_lambda", 1e-8, 1.0, log=True),
        "n_jobs": -1,
        "verbose": -1,
    }


def catboost_space(trial: Any) -> dict[str, Any]:
    return {
        "iterations": trial.suggest_int("model__iterations", 200, 1500),
        "depth": trial.suggest_int("model__depth", 4, 10),
        "learning_rate": trial.suggest_float("model__learning_rate", 1e-3, 0.3, log=True),
        "l2_leaf_reg": trial.suggest_float("model__l2_leaf_reg", 1.0, 10.0),
        "subsample": trial.suggest_float("model__subsample", 0.5, 1.0),
        "verbose": False,
        "allow_writing_files": False,
    }
