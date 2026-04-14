"""Two-level model family registry with decorator-based plugin registration.

Every family module (``sklearn_family``, ``boosting_family`` …) is imported
by ``services.training.families.__init__`` so decorator side-effects fire.
Missing optional libraries are handled by soft-guarded imports inside each
module — absent libs simply skip their variants without breaking discovery.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Sequence

from services.training.base import ModelAdapter


@dataclass
class FamilySpec:
    name: str
    requires: tuple[str, ...] = ()
    variants: dict[str, type[ModelAdapter]] = field(default_factory=dict)
    discover: Callable[[], None] | None = None


class FamilyRegistry:
    _families: dict[str, FamilySpec] = {}

    # --- Registration ---

    @classmethod
    def register_family(
        cls, name: str, *, requires: Sequence[str] = ()
    ) -> Callable[[Callable[[], None]], Callable[[], None]]:
        def _decorator(fn: Callable[[], None]) -> Callable[[], None]:
            spec = cls._families.setdefault(
                name, FamilySpec(name=name, requires=tuple(requires))
            )
            spec.discover = fn
            fn()
            return fn

        return _decorator

    @classmethod
    def register_variant(
        cls, family: str, variant: str
    ) -> Callable[[type[ModelAdapter]], type[ModelAdapter]]:
        def _decorator(adapter_cls: type[ModelAdapter]) -> type[ModelAdapter]:
            spec = cls._families.setdefault(family, FamilySpec(name=family))
            adapter_cls.family = family
            adapter_cls.variant = variant
            spec.variants[variant] = adapter_cls
            return adapter_cls

        return _decorator

    # --- Lookup ---

    @classmethod
    def get(cls, family: str, variant: str) -> type[ModelAdapter]:
        return cls._families[family].variants[variant]

    @classmethod
    def families(cls) -> list[str]:
        return sorted(cls._families)

    @classmethod
    def variants(cls, family: str) -> list[str]:
        return sorted(cls._families[family].variants)

    @classmethod
    def discover_all(
        cls,
        include: Sequence[str] | None = None,
        exclude: Sequence[str] = (),
        include_variants: dict[str, Sequence[str]] | None = None,
        exclude_variants: dict[str, Sequence[str]] | None = None,
    ) -> Iterator[tuple[str, str, type[ModelAdapter]]]:
        for family, spec in sorted(cls._families.items()):
            if include is not None and family not in include:
                continue
            if family in exclude:
                continue
            include_set = (
                set(include_variants[family]) if include_variants and family in include_variants else None
            )
            exclude_set = (
                set(exclude_variants[family]) if exclude_variants and family in exclude_variants else set()
            )
            for variant, adapter_cls in sorted(spec.variants.items()):
                if include_set is not None and variant not in include_set:
                    continue
                if variant in exclude_set:
                    continue
                yield family, variant, adapter_cls
