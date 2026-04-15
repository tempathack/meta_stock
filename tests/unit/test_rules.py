"""Unit tests for the three pure anomaly-rule functions."""

from __future__ import annotations

import math

import pytest

from services.flink_alerts.rules import (
    compute_gap,
    compute_return_zscore,
    compute_volume_spike,
)


# ---- compute_return_zscore ------------------------------------------------


def test_return_zscore_returns_none_when_window_too_short():
    assert compute_return_zscore(current_return=0.01, window=[0.001, 0.002]) is None


def test_return_zscore_returns_none_when_std_zero():
    # constant series → std == 0 → z undefined
    assert compute_return_zscore(current_return=0.01, window=[0.0] * 30) is None


def test_return_zscore_positive_for_large_positive_return():
    window = [0.0005 * ((-1) ** i) for i in range(30)]  # tiny oscillation, ~0 mean, tiny std
    z = compute_return_zscore(current_return=0.02, window=window)
    assert z is not None and z > 5.0


def test_return_zscore_negative_for_large_negative_return():
    window = [0.0005 * ((-1) ** i) for i in range(30)]
    z = compute_return_zscore(current_return=-0.02, window=window)
    assert z is not None and z < -5.0


# ---- compute_volume_spike -------------------------------------------------


def test_volume_spike_returns_none_when_window_too_short():
    assert compute_volume_spike(current_volume=1_000_000, window=[100]) is None


def test_volume_spike_returns_none_when_mean_zero():
    assert compute_volume_spike(current_volume=100, window=[0] * 30) is None


def test_volume_spike_ratio_matches_manual_calc():
    window = [100] * 30
    ratio = compute_volume_spike(current_volume=500, window=window)
    assert ratio == pytest.approx(5.0)


# ---- compute_gap ----------------------------------------------------------


def test_gap_returns_none_when_prev_close_is_none():
    assert compute_gap(session_open=100.0, prev_session_close=None) is None


def test_gap_returns_none_when_prev_close_zero():
    assert compute_gap(session_open=100.0, prev_session_close=0.0) is None


def test_gap_positive_for_gap_up():
    g = compute_gap(session_open=103.0, prev_session_close=100.0)
    assert g == pytest.approx(0.03)


def test_gap_negative_for_gap_down():
    g = compute_gap(session_open=97.0, prev_session_close=100.0)
    assert g == pytest.approx(-0.03)


def test_gap_finite_when_both_valid():
    g = compute_gap(session_open=100.0, prev_session_close=99.0)
    assert g is not None and math.isfinite(g)
