"""sktime ML family: reduction-based forecasters + native time-series learners.

Includes ROCKET and TimeSeriesForest (time-series trees) the user specifically
asked for, plus KNN-based TS regression and a reduction wrapper over Ridge.
"""

from __future__ import annotations

from typing import Any

from services.training.families.adapters import _SktimeForecasterAdapter
from services.training.families.base import FamilyRegistry
from services.training.families.sktime_search_spaces import (
    knn_ts_space,
    reduction_window_space,
    rocket_space,
    ts_forest_space,
)


def _supports_no_exog(self):  # noqa: ANN001
    return False


@FamilyRegistry.register_family("sktime_ml", requires=("sktime",))
def discover() -> None:
    # Reduction: wrap any sklearn regressor as a sktime forecaster.
    try:
        from sklearn.linear_model import Ridge
        from sktime.forecasting.compose import make_reduction
    except ImportError:
        make_reduction = None  # type: ignore[assignment]
        Ridge = None  # type: ignore[assignment]

    if make_reduction is not None and Ridge is not None:

        class _ReductionRidge(_SktimeForecasterAdapter):
            _model_search_space = staticmethod(reduction_window_space)

            def _build_forecaster(self, model_kwargs: dict[str, Any]) -> Any:
                window_length = int(model_kwargs.pop("window_length", 20))
                return make_reduction(
                    Ridge(),
                    window_length=window_length,
                    strategy="recursive",
                )

        FamilyRegistry.register_variant("sktime_ml", "ReductionRidge")(_ReductionRidge)

    # ROCKET (randomized convolutional kernels) — univariate TS regression wrapped
    # in a reduction forecaster.
    try:
        from sklearn.linear_model import RidgeCV
        from sktime.regression.kernel_based import RocketRegressor
    except ImportError:
        RocketRegressor = None  # type: ignore[assignment]
        RidgeCV = None  # type: ignore[assignment]

    if RocketRegressor is not None and "make_reduction" in locals() and make_reduction is not None:

        class _Rocket(_SktimeForecasterAdapter):
            _model_search_space = staticmethod(rocket_space)

            def _build_forecaster(self, model_kwargs: dict[str, Any]) -> Any:
                num_kernels = int(model_kwargs.pop("num_kernels", 2000))
                return make_reduction(
                    RocketRegressor(num_kernels=num_kernels),
                    window_length=40,
                    strategy="recursive",
                )

        FamilyRegistry.register_variant("sktime_ml", "RocketRegressor")(_Rocket)

    # Time-series trees: TimeSeriesForestRegressor wrapped in make_reduction.
    try:
        from sktime.regression.interval_based import TimeSeriesForestRegressor
    except ImportError:
        TimeSeriesForestRegressor = None  # type: ignore[assignment]

    if (
        TimeSeriesForestRegressor is not None
        and "make_reduction" in locals()
        and make_reduction is not None
    ):

        class _TSForest(_SktimeForecasterAdapter):
            _model_search_space = staticmethod(ts_forest_space)

            def _build_forecaster(self, model_kwargs: dict[str, Any]) -> Any:
                return make_reduction(
                    TimeSeriesForestRegressor(**model_kwargs),
                    window_length=40,
                    strategy="recursive",
                )

        FamilyRegistry.register_variant("sktime_ml", "TimeSeriesForest")(_TSForest)

    # KNN time-series regressor (dtw / euclidean).
    try:
        from sktime.regression.distance_based import KNeighborsTimeSeriesRegressor
    except ImportError:
        KNeighborsTimeSeriesRegressor = None  # type: ignore[assignment]

    if (
        KNeighborsTimeSeriesRegressor is not None
        and "make_reduction" in locals()
        and make_reduction is not None
    ):

        class _KNNTs(_SktimeForecasterAdapter):
            _model_search_space = staticmethod(knn_ts_space)

            def _build_forecaster(self, model_kwargs: dict[str, Any]) -> Any:
                return make_reduction(
                    KNeighborsTimeSeriesRegressor(**model_kwargs),
                    window_length=40,
                    strategy="recursive",
                )

        FamilyRegistry.register_variant("sktime_ml", "KNeighborsTimeSeries")(_KNNTs)
