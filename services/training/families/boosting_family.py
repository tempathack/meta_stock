"""XGBoost / LightGBM / CatBoost adapters (AutoML-pipeline-wrapped)."""

from __future__ import annotations

from services.training.families.adapters import _AutoMLRegressorAdapter
from services.training.families.base import FamilyRegistry
from services.training.families.boosting_search_spaces import (
    catboost_space,
    lgbm_space,
    xgb_space,
)


try:
    from xgboost import XGBRegressor

    HAVE_XGB = True
except ImportError:
    HAVE_XGB = False

try:
    from lightgbm import LGBMRegressor

    HAVE_LGBM = True
except ImportError:
    HAVE_LGBM = False

try:
    from catboost import CatBoostRegressor

    HAVE_CATBOOST = True
except ImportError:
    HAVE_CATBOOST = False


@FamilyRegistry.register_family("boosting", requires=("xgboost", "lightgbm", "catboost"))
def discover() -> None:
    if HAVE_XGB:

        class _XGB(_AutoMLRegressorAdapter):
            _estimator_cls = XGBRegressor
            _model_search_space = staticmethod(xgb_space)

        FamilyRegistry.register_variant("boosting", "XGBRegressor")(_XGB)

    if HAVE_LGBM:

        class _LGBM(_AutoMLRegressorAdapter):
            _estimator_cls = LGBMRegressor
            _model_search_space = staticmethod(lgbm_space)

        FamilyRegistry.register_variant("boosting", "LGBMRegressor")(_LGBM)

    if HAVE_CATBOOST:

        class _CatBoost(_AutoMLRegressorAdapter):
            _estimator_cls = CatBoostRegressor
            _model_search_space = staticmethod(catboost_space)

        FamilyRegistry.register_variant("boosting", "CatBoostRegressor")(_CatBoost)
