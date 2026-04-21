"""Custom Strawberry scalars.

Strawberry's built-ins already handle ``datetime``, ``date``, and ``Decimal``.
We only need a permissive ``JSON`` scalar for JSONB columns (``alerts.context``,
``latest_scores.context``, ``trained_models.best_params``, etc.) and the TA
column map on bar types.
"""

from __future__ import annotations

import json
from typing import Any, NewType

import strawberry

JSON = strawberry.scalar(
    NewType("JSON", object),
    description="Arbitrary JSON value (maps to JSONB columns).",
    serialize=lambda v: v,
    parse_value=lambda v: v,
)


def coerce_jsonb(value: Any) -> Any:
    """asyncpg returns JSONB as a JSON string when no codec is registered.

    Unwrap to a Python dict/list so the scalar emits real JSON, not a string.
    """
    if isinstance(value, (dict, list)) or value is None:
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value
