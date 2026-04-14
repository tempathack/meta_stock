"""Recursive target — only h=1 trained, rolled forward at predict time."""

from __future__ import annotations

from typing import Sequence

import pandas as pd

from services.training.base import HorizonSpec, TargetGenerator
from services.training.targets.transforms import build_target_series


class RecursiveTarget(TargetGenerator):
    kind = "recursive"

    def make(
        self,
        features: pd.DataFrame,
        horizons: Sequence[int],
        target_kind: str,
        price_column: str,
    ) -> tuple[pd.DataFrame, list[HorizonSpec]]:
        spec = HorizonSpec.for_horizon(1)
        series = build_target_series(features, 1, target_kind, price_column)
        y_df = series.to_frame(spec.target_column)
        return y_df, [spec]
