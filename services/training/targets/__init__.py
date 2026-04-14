from services.training.targets.direct import DirectMultiHorizonTarget
from services.training.targets.multi_output import MultiOutputTarget
from services.training.targets.recursive import RecursiveTarget
from services.training.targets.transforms import build_target_series


def get_target_generator(strategy: str):
    if strategy == "direct":
        return DirectMultiHorizonTarget()
    if strategy == "multi_output":
        return MultiOutputTarget()
    if strategy == "recursive":
        return RecursiveTarget()
    raise ValueError(f"unknown target strategy: {strategy!r}")


__all__ = [
    "DirectMultiHorizonTarget",
    "MultiOutputTarget",
    "RecursiveTarget",
    "build_target_series",
    "get_target_generator",
]
