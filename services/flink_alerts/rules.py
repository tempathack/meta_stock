"""Pure anomaly-rule functions — no Flink runtime dependency.

Each function takes the minimal state it needs (current value + a window)
and returns the metric value, or ``None`` when undefined (too-short window,
zero std/mean, null previous close). The stateful ``AnomalyDetector``
(detector.py) manages the windows; this module is deliberately trivial so
it is trivially testable.
"""

from __future__ import annotations

import math
from statistics import fmean, pstdev
from typing import Sequence


def compute_return_zscore(
    current_return: float,
    window: Sequence[float],
    min_window: int = 20,
) -> float | None:
    """Z-score of ``current_return`` against the rolling ``window``.

    Returns ``None`` if ``len(window) < min_window`` or the window's
    population std is zero (z undefined).
    """
    if len(window) < min_window:
        return None
    mu = fmean(window)
    sigma = pstdev(window)
    if sigma == 0.0 or not math.isfinite(sigma):
        return None
    return (current_return - mu) / sigma


def compute_volume_spike(
    current_volume: float,
    window: Sequence[float],
    min_window: int = 20,
) -> float | None:
    """Ratio of ``current_volume`` to the rolling mean of ``window``.

    Returns ``None`` if window too short or rolling mean is zero.
    """
    if len(window) < min_window:
        return None
    mu = fmean(window)
    if mu <= 0.0 or not math.isfinite(mu):
        return None
    return current_volume / mu


def compute_gap(
    session_open: float,
    prev_session_close: float | None,
) -> float | None:
    """Relative gap between ``session_open`` and ``prev_session_close``.

    Returns ``None`` if ``prev_session_close`` is ``None`` or zero. Signed:
    positive = gap up, negative = gap down.
    """
    if prev_session_close is None or prev_session_close == 0.0:
        return None
    return (session_open - prev_session_close) / prev_session_close
