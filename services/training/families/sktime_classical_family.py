"""sktime classical/statistical forecasters: ARIMA, ETS, Theta, Naive…"""

from __future__ import annotations

from services.training.families.adapters import _SktimeForecasterAdapter
from services.training.families.base import FamilyRegistry
from services.training.families.sktime_search_spaces import (
    arima_space,
    auto_arima_space,
    ets_space,
    naive_space,
    theta_space,
)


@FamilyRegistry.register_family("sktime_classical", requires=("sktime",))
def discover() -> None:
    try:
        from sktime.forecasting.arima import ARIMA
    except ImportError:
        ARIMA = None
    try:
        from sktime.forecasting.statsforecast import StatsForecastAutoARIMA as AutoARIMA
    except ImportError:
        try:
            from sktime.forecasting.arima import AutoARIMA
        except ImportError:
            AutoARIMA = None
    try:
        from sktime.forecasting.ets import AutoETS
    except ImportError:
        AutoETS = None
    try:
        from sktime.forecasting.theta import ThetaForecaster
    except ImportError:
        ThetaForecaster = None
    try:
        from sktime.forecasting.naive import NaiveForecaster
    except ImportError:
        NaiveForecaster = None

    def _supports_no_exog(self):  # type: ignore[no-redef]
        return False

    if ARIMA is not None:

        class _ARIMA(_SktimeForecasterAdapter):
            _forecaster_cls = ARIMA
            _model_search_space = staticmethod(arima_space)
            supports_exogenous = _supports_no_exog  # type: ignore[assignment]

        FamilyRegistry.register_variant("sktime_classical", "ARIMA")(_ARIMA)

    if AutoARIMA is not None:

        class _AutoARIMA(_SktimeForecasterAdapter):
            _forecaster_cls = AutoARIMA
            _model_search_space = staticmethod(auto_arima_space)
            supports_exogenous = _supports_no_exog  # type: ignore[assignment]

        FamilyRegistry.register_variant("sktime_classical", "AutoARIMA")(_AutoARIMA)

    if AutoETS is not None:

        class _AutoETS(_SktimeForecasterAdapter):
            _forecaster_cls = AutoETS
            _model_search_space = staticmethod(ets_space)
            supports_exogenous = _supports_no_exog  # type: ignore[assignment]

        FamilyRegistry.register_variant("sktime_classical", "AutoETS")(_AutoETS)

    if ThetaForecaster is not None:

        class _Theta(_SktimeForecasterAdapter):
            _forecaster_cls = ThetaForecaster
            _model_search_space = staticmethod(theta_space)
            supports_exogenous = _supports_no_exog  # type: ignore[assignment]

        FamilyRegistry.register_variant("sktime_classical", "Theta")(_Theta)

    if NaiveForecaster is not None:

        class _Naive(_SktimeForecasterAdapter):
            _forecaster_cls = NaiveForecaster
            _model_search_space = staticmethod(naive_space)
            supports_exogenous = _supports_no_exog  # type: ignore[assignment]

        FamilyRegistry.register_variant("sktime_classical", "Naive")(_Naive)
