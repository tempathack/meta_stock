"""Optuna storage URL helpers.

For sqlite URLs we ensure the parent directory exists so tests / cold starts
don't fail on "unable to open database".
"""

from __future__ import annotations

from pathlib import Path


def resolve_optuna_storage(url: str) -> str:
    if url.startswith("sqlite:///"):
        path = Path(url.removeprefix("sqlite:///"))
        path.parent.mkdir(parents=True, exist_ok=True)
    return url
