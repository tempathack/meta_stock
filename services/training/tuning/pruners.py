"""Pruner factory — chooses the Optuna pruner based on env selection."""

from __future__ import annotations

from typing import Any


def build_pruner(kind: str) -> Any:
    import optuna

    if kind == "median":
        return optuna.pruners.MedianPruner(n_warmup_steps=3)
    if kind == "hyperband":
        return optuna.pruners.HyperbandPruner()
    if kind == "none":
        return optuna.pruners.NopPruner()
    raise ValueError(f"unknown pruner kind: {kind!r}")
