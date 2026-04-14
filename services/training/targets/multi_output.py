"""Multi-output target — all horizons as one y matrix (for native multi-output libs)."""

from __future__ import annotations

from typing import Sequence

import pandas as pd

from services.training.base import HorizonSpec, TargetGenerator
from services.training.targets.transforms import build_target_series


class MultiOutputTarget(TargetGenerator):
    kind = "multi_output"

    def make(
        self,
        features: pd.DataFrame,
        horizons: Sequence[int],
        target_kind: str,
        price_column: str,
    ) -> tuple[pd.DataFrame, list[HorizonSpec]]:
        specs = [HorizonSpec.for_horizon(h) for h in horizons]
        cols = {
            s.target_column: build_target_series(
                features, s.h, target_kind, price_column
            )
            for s in specs
        }
        y_df = pd.DataFrame(cols)
        return y_df, specs
