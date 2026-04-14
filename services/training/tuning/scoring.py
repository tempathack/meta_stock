"""Time-series CV scoring and metric registry.

The scorer iterates folds from either a sktime splitter (``.split(y)`` yields
index arrays on ``y``'s integer positions) or a sklearn splitter
(``.split(X, y)`` yields positional index arrays). Both paths converge to
fit/predict on the adapter.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable

import numpy as np
import pandas as pd


def _rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def _mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def _mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.where(y_true == 0, np.nan, y_true)
    return float(np.nanmean(np.abs((y_true - y_pred) / denom)))


def _smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = (np.abs(y_true) + np.abs(y_pred)) / 2.0
    mask = denom != 0
    if not np.any(mask):
        return float("nan")
    return float(np.mean(np.abs(y_true[mask] - y_pred[mask]) / denom[mask]))


def _directional_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.sign(y_true) == np.sign(y_pred)))


METRICS: dict[str, Callable[[np.ndarray, np.ndarray], float]] = {
    "rmse": _rmse,
    "mae": _mae,
    "mape": _mape,
    "smape": _smape,
    "directional_accuracy": _directional_accuracy,
}


def _iter_splits(
    splitter: Any, y: pd.Series, X: pd.DataFrame | None
) -> Iterable[tuple[np.ndarray, np.ndarray]]:
    yield from splitter.split(y, X)


def score_with_splitter(
    adapter_factory: Callable[[], Any],
    y: pd.Series,
    X: pd.DataFrame | None,
    splitter: Any,
    metric: str,
    *,
    fh_for_fit: list[int] | None = None,
) -> float:
    if metric not in METRICS:
        raise KeyError(f"unknown metric {metric!r}; known: {sorted(METRICS)}")
    metric_fn = METRICS[metric]

    fold_scores: list[float] = []
    for train_idx, val_idx in _iter_splits(splitter, y, X):
        y_train = y.iloc[train_idx]
        y_val = y.iloc[val_idx]
        X_train = X.iloc[train_idx] if X is not None else None
        X_val = X.iloc[val_idx] if X is not None else None

        adapter = adapter_factory()
        adapter.fit(y_train, X_train)
        # sktime forecasters require fh at fit or predict time; sklearn
        # adapters ignore it. Default to the full validation range when the
        # caller didn't pass an explicit horizon list.
        fh = fh_for_fit if fh_for_fit is not None else list(range(1, len(y_val) + 1))
        preds = adapter.predict(X_val, fh=fh)
        # Align preds to y_val index where possible.
        if hasattr(preds, "reindex"):
            preds_aligned = preds.reindex(y_val.index)
            if preds_aligned.isna().all():
                preds_aligned = preds.iloc[: len(y_val)]
                preds_aligned.index = y_val.index
        else:
            preds_aligned = pd.Series(np.asarray(preds)[: len(y_val)], index=y_val.index)
        mask = (~y_val.isna()) & (~preds_aligned.isna())
        if not mask.any():
            continue
        fold_scores.append(
            metric_fn(y_val[mask].to_numpy(), preds_aligned[mask].to_numpy())
        )

    if not fold_scores:
        return float("inf")
    return float(np.mean(fold_scores))
