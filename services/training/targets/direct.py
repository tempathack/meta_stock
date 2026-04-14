"""Direct multi-horizon target — one model per horizon."""

from __future__ import annotations

from typing import Sequence

import pandas as pd

from services.training.base import HorizonSpec, TargetGenerator
from services.training.targets.transforms import build_target_series


class DirectMultiHorizonTarget(TargetGenerator):
    kind = "direct"

    def make(
        self,
        features: pd.DataFrame,
        horizons: Sequence[int],
        target_kind: str,
        price_column: str,
    ) -> tuple[pd.DataFrame, list[HorizonSpec]]:
        specs: list[HorizonSpec] = []
        targets: list[pd.Series] = []
        for h in horizons:
            series = build_target_series(features, h, target_kind, price_column)
            targets.append(series)
            specs.append(HorizonSpec.for_horizon(h))
        y_df = pd.concat(targets, axis=1)
        y_df.columns = [s.target_column for s in specs]
        return y_df, specs
