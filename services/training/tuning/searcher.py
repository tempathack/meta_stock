"""Optuna-driven hyperparameter search."""

from __future__ import annotations

from typing import Any

import pandas as pd

from services.training.base import HyperparameterSearcher, ModelAdapter
from services.training.tuning.pruners import build_pruner
from services.training.tuning.scoring import score_with_splitter
from services.training.tuning.storage import resolve_optuna_storage


class OptunaSearcher(HyperparameterSearcher):
    def __init__(
        self,
        storage_url: str,
        *,
        pruner_kind: str = "median",
        seed: int = 42,
    ) -> None:
        self._storage_url = resolve_optuna_storage(storage_url)
        self._pruner_kind = pruner_kind
        self._seed = seed

    def search(
        self,
        adapter_cls: type[ModelAdapter],
        y: pd.Series,
        X: pd.DataFrame | None,
        splitter: Any,
        *,
        n_trials: int,
        timeout_sec: int | None,
        metric: str,
        direction: str,
        study_name: str,
    ) -> tuple[dict[str, Any] | None, Any]:
        import optuna
        from optuna.samplers import TPESampler

        sampler = TPESampler(seed=self._seed)
        pruner = build_pruner(self._pruner_kind)
        study = optuna.create_study(
            study_name=study_name,
            storage=self._storage_url,
            direction=direction,
            sampler=sampler,
            pruner=pruner,
            load_if_exists=True,
        )

        def _objective(trial: Any) -> float:
            probe = adapter_cls()
            params = probe.search_space(trial)

            def _factory() -> ModelAdapter:
                return adapter_cls(params)

            return score_with_splitter(_factory, y, X, splitter, metric)

        study.optimize(
            _objective,
            n_trials=n_trials,
            timeout=timeout_sec,
            gc_after_trial=True,
            catch=(Exception,),
        )

        import optuna.trial as _trial_mod

        # Return (None, study) when every trial failed so the caller can log
        # a 'no viable trial' skip instead of blowing up on FixedTrial({}).
        completed = [
            t for t in study.trials if t.state == _trial_mod.TrialState.COMPLETE
        ]
        if not completed:
            return None, study

        direction_min = direction == "minimize"
        best_trial = min(
            completed,
            key=lambda t: t.value if t.value is not None else float("inf"),
        ) if direction_min else max(
            completed,
            key=lambda t: t.value if t.value is not None else float("-inf"),
        )
        fixed = _trial_mod.FixedTrial(best_trial.params)
        reconstructed = adapter_cls().search_space(fixed)
        return reconstructed, study
