"""Transformer registry — sktime/custom preprocessing steps.

Populated at import time by decorator calls in
``services.training.preprocessing.steps``. Consumed by
:class:`SktimePreprocessingPipeline.from_config` when it resolves env-driven
``TRAINING_PREPROC_STEPS`` entries.
"""

from __future__ import annotations

from typing import Any, Callable

_REGISTRY: dict[str, Callable[..., Any]] = {}


def register_transformer(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def _decorator(factory: Callable[..., Any]) -> Callable[..., Any]:
        if name in _REGISTRY:
            raise ValueError(f"transformer {name!r} already registered")
        _REGISTRY[name] = factory
        return factory

    return _decorator


def resolve_transformer(name: str, params: dict[str, Any] | None = None) -> Any:
    if name not in _REGISTRY:
        raise KeyError(
            f"unknown transformer {name!r}; known: {sorted(_REGISTRY)}"
        )
    return _REGISTRY[name](**(params or {}))


def list_transformers() -> list[str]:
    return sorted(_REGISTRY)
