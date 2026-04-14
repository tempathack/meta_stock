"""Training service — batch ML pipeline for the stock platform.

Public surface: ``TrainingConfig`` plus ABCs from ``base``; the orchestrator
is imported lazily from submodules to keep import cost bounded.
"""

from services.training.base import (
    ArtifactStore,
    DataLoader,
    DatasetSpec,
    Evaluator,
    FeatureBuilder,
    HorizonSpec,
    HyperparameterSearcher,
    ModelAdapter,
    PredictionLogEntry,
    PredictionRow,
    TargetGenerator,
    TrainingResult,
    TrainingTask,
)
from services.training.config import TrainingConfig

__all__ = [
    "ArtifactStore",
    "DataLoader",
    "DatasetSpec",
    "Evaluator",
    "FeatureBuilder",
    "HorizonSpec",
    "HyperparameterSearcher",
    "ModelAdapter",
    "PredictionLogEntry",
    "PredictionRow",
    "TargetGenerator",
    "TrainingConfig",
    "TrainingResult",
    "TrainingTask",
]
