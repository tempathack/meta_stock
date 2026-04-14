"""Preprocessing mixin for ingestions.

Mix into any :class:`BaseIngestion` subclass to inject a list of preprocessing
steps between ``fetch`` and ``ingest``. Each step is a callable that takes the
previous step's output and returns the next step's input — the pipeline is a
simple left-fold.

``transform`` delegates to ``super().transform`` first, so this mixin composes
cleanly with other transform-overriding mixins (e.g. :class:`TAFeaturesMixin`)
as long as ``BaseIngestion`` remains in the MRO.

Example
-------
>>> class IntradayIngestion(PreprocessingMixin, BaseIngestion):
...     preprocessing_steps = [drop_weekends, dedup_by_timestamp]
...
...     def fetch(self) -> pd.DataFrame: ...
...     def ingest(self, df: pd.DataFrame) -> None: ...
"""

from __future__ import annotations

import logging
from typing import Any, Callable

PreprocessStep = Callable[[Any], Any]

_log = logging.getLogger("ingestion.preprocessing")


class PreprocessingMixin:
    preprocessing_steps: list[PreprocessStep] = []

    def transform(self, raw: Any) -> Any:
        data = super().transform(raw)  # type: ignore[misc]
        for step in self.preprocessing_steps:
            step_name = getattr(step, "__name__", step.__class__.__name__)
            _log.debug("preprocess_step_start", extra={"step": step_name})
            data = step(data)
            _log.debug("preprocess_step_complete", extra={"step": step_name})
        return data
