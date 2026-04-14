"""Holdout evaluator — fits the best adapter, computes metrics on held-out tail."""

from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd

from services.training.base import Evaluator, ModelAdapter
from services.training.tuning.scoring import METRICS


class HoldoutEvaluator(Evaluator):
    def evaluate(
        self,
        adapter: ModelAdapter,
        y_holdout: pd.Series,
        X_holdout: pd.DataFrame | None,
        metrics: Sequence[str],
    ) -> dict[str, float]:
        preds = adapter.predict(
            X_holdout, fh=list(range(1, len(y_holdout) + 1))
        )
        if hasattr(preds, "reindex"):
            aligned = preds.reindex(y_holdout.index)
            if aligned.isna().all():
                aligned = pd.Series(
                    np.asarray(preds)[: len(y_holdout)], index=y_holdout.index
                )
        else:
            aligned = pd.Series(
                np.asarray(preds)[: len(y_holdout)], index=y_holdout.index
            )
        mask = (~y_holdout.isna()) & (~aligned.isna())
        y_true = y_holdout[mask].to_numpy()
        y_pred = aligned[mask].to_numpy()
        out: dict[str, float] = {}
        for m in metrics:
            if m in METRICS and y_true.size > 0:
                out[m] = METRICS[m](y_true, y_pred)
            else:
                out[m] = float("nan")
        return out
