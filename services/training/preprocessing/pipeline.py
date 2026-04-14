"""Fixed (non-tuned) sktime preprocessing pipeline.

Applied before the Optuna-tuned sklearn AutoML pipeline. Used for stationary
transforms that should always apply regardless of the model variant.
"""

from __future__ import annotations

from typing import Any, Sequence

import pandas as pd

# Importing ``steps`` registers all decorators.
from services.training.preprocessing import steps as _steps  # noqa: F401
from services.training.preprocessing.registry import resolve_transformer


class SktimePreprocessingPipeline:
    """Thin wrapper around a list of sktime transformers applied in order."""

    def __init__(self, transformers: Sequence[Any]) -> None:
        self._transformers = list(transformers)
        self._fitted = False

    @classmethod
    def from_config(cls, steps_cfg: Sequence[dict]) -> "SktimePreprocessingPipeline":
        tfs = []
        for entry in steps_cfg or []:
            name = entry["name"]
            params = entry.get("params", {})
            tfs.append(resolve_transformer(name, params))
        return cls(tfs)

    def fit_transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = X
        for tf in self._transformers:
            out = tf.fit_transform(out)
        self._fitted = True
        return out

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = X
        for tf in self._transformers:
            out = tf.transform(out)
        return out

    def __len__(self) -> int:
        return len(self._transformers)
