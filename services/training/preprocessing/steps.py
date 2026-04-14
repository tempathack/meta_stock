"""Factory functions for sktime preprocessing transformers.

Each function is decorated with ``@register_transformer("name")`` so it's
addressable from ``TRAINING_PREPROC_STEPS`` JSON. Soft-guarded so missing
optional imports don't break module load.
"""

from __future__ import annotations

from services.training.preprocessing.registry import register_transformer


@register_transformer("detrender")
def _detrender(**kwargs):
    from sktime.transformations.series.detrend import Detrender

    return Detrender(**kwargs)


@register_transformer("deseasonalizer")
def _deseasonalizer(**kwargs):
    from sktime.transformations.series.detrend import Deseasonalizer

    return Deseasonalizer(**kwargs)


@register_transformer("differencer")
def _differencer(**kwargs):
    from sktime.transformations.series.difference import Differencer

    return Differencer(**kwargs)


@register_transformer("boxcox")
def _boxcox(**kwargs):
    from sktime.transformations.series.boxcox import BoxCoxTransformer

    return BoxCoxTransformer(**kwargs)


@register_transformer("log")
def _log(**kwargs):
    from sktime.transformations.series.boxcox import LogTransformer

    return LogTransformer(**kwargs)


@register_transformer("scaled_logit")
def _scaled_logit(**kwargs):
    from sktime.transformations.series.scaledlogit import ScaledLogitTransformer

    return ScaledLogitTransformer(**kwargs)


@register_transformer("lagger")
def _lagger(**kwargs):
    from sktime.transformations.series.lag import Lag

    return Lag(**kwargs)
