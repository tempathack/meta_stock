"""Shared date-range resolution for historical ingestions.

Historical ingestions (yfinance, FRED, …) all accept either a lookback window
(``lookback_days``) or an explicit ``start_date`` / ``end_date`` pair. This
helper centralizes the "exactly one of" validation.
"""

from __future__ import annotations

from datetime import date, timedelta


def resolve_range(
    *,
    lookback_days: int | None,
    start_date: date | None,
    end_date: date | None,
) -> tuple[date, date]:
    """Return ``(start, end)`` from either a lookback window or explicit bounds.

    Exactly one of ``lookback_days`` or the ``start_date``/``end_date`` pair
    must be set. Raises :class:`ValueError` on ambiguous or missing input.
    """
    has_lookback = lookback_days is not None
    has_range = start_date is not None and end_date is not None

    if has_lookback and (start_date is not None or end_date is not None):
        raise ValueError("Specify either lookback_days OR start_date/end_date, not both")
    if not has_lookback and not has_range:
        raise ValueError("Specify lookback_days or both start_date and end_date")

    if has_lookback:
        assert lookback_days is not None
        if lookback_days <= 0:
            raise ValueError("lookback_days must be positive")
        end = date.today()
        return end - timedelta(days=lookback_days), end

    assert start_date is not None and end_date is not None
    if start_date >= end_date:
        raise ValueError("start_date must be strictly before end_date")
    return start_date, end_date
