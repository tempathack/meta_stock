"""Family-agnostic training orchestrator.

Iterates ``(family × variant × horizon)``, builds a ``TrainingTask`` for
each, and delegates to :func:`training_loop.train_one`. Per-ticker vs pooled
mode affects only ticker grouping, not the loop body.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

from services.training import db as training_db
from services.training.base import (
    HorizonSpec,
    TrainingResult,
    TrainingTask,
)
from services.training.config import TrainingConfig
from services.training.data import FeatureMerger, PostgresDataLoader, feature_schema_hash
from services.training.families import FamilyRegistry  # triggers discovery
from services.training.families.adapters import set_automl_context
from services.training.persistence import FilesystemArtifactStore, S3ArtifactStore
from services.training.persistence.filesystem_store import FilesystemArtifactStore as _FS
from services.training.targets import get_target_generator
from services.training.training_loop import train_one
from services.training.tuning import OptunaSearcher


log = logging.getLogger("training.orchestrator")

POOLED_TICKER_FEATURE = "ticker_id"


def _resolve_window(cfg: TrainingConfig) -> tuple[date, date]:
    today = datetime.now(timezone.utc).date()
    end = cfg.end_date or today
    start = cfg.start_date or (end - timedelta(days=cfg.lookback_days))
    return start, end


def _holdout_bounds(
    X: pd.DataFrame, holdout_days: int
) -> tuple[date, date, date, date]:
    ts = X.index.get_level_values("ts").sort_values().unique()
    train_start = pd.Timestamp(ts.min()).date()
    if len(ts) <= holdout_days:
        split_ts = ts[-1]
    else:
        split_ts = ts[-holdout_days]
    train_end = pd.Timestamp(split_ts).date()
    holdout_start = pd.Timestamp(split_ts).date()
    holdout_end = pd.Timestamp(ts.max()).date()
    return train_start, train_end, holdout_start, holdout_end


def _pool_encode_ticker(X: pd.DataFrame) -> pd.DataFrame:
    tickers = X.index.get_level_values("ticker")
    codes, _ = pd.factorize(tickers, sort=True)
    out = X.copy()
    out[POOLED_TICKER_FEATURE] = codes.astype(float)
    return out


class TrainingOrchestrator:
    def __init__(self, cfg: TrainingConfig) -> None:
        self._cfg = cfg
        self._loader = PostgresDataLoader(cfg.postgres_dsn)
        self._feature_builder = FeatureMerger()
        self._target_gen = get_target_generator(cfg.target_strategy)
        self._artifact_store = (
            FilesystemArtifactStore(cfg.artifact_root)
            if cfg.artifact_backend == "filesystem"
            else S3ArtifactStore(cfg.s3_bucket or "undefined-bucket")
        )
        self._searcher = OptunaSearcher(
            cfg.optuna_storage_url,
            pruner_kind=cfg.optuna_pruner,
            seed=cfg.random_seed,
        )

    # --- Data prep ---

    def _prepare_dataset(self) -> tuple[pd.DataFrame, pd.DataFrame, list[HorizonSpec]]:
        start, end = _resolve_window(self._cfg)
        log.info(
            "loading training data",
            extra={
                "tickers": len(self._cfg.tickers),
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
        )
        bars = self._loader.load_bars(self._cfg.tickers, start, end)
        if bars.empty:
            raise RuntimeError("no bars returned for configured tickers/window")
        fred = self._loader.load_fred(self._cfg.fred_indicators, start, end)
        features = self._feature_builder.build(bars, fred)

        targets_df, horizon_specs = self._target_gen.make(
            features,
            self._cfg.horizons,
            self._cfg.target_kind,
            self._cfg.price_column,
        )

        # Feature matrix: numeric columns only, drop target / ID cols.
        feature_cols = [
            c
            for c in features.columns
            if c not in ("ingested_at",)
            and pd.api.types.is_numeric_dtype(features[c])
        ]
        X = features[feature_cols].astype(float)

        if self._cfg.pooled:
            X = _pool_encode_ticker(X)

        # Drop rows with all-NaN features (e.g. warm-up TA); fill remaining
        # NaNs per-ticker with column median so estimators that can't handle
        # NaN natively (Ridge, SVR, ...) don't crash when the AutoML slot
        # doesn't pick an imputer.
        X = X.replace([np.inf, -np.inf], np.nan).dropna(how="all")
        X = X.groupby(level="ticker", group_keys=False).apply(
            lambda g: g.fillna(g.median(numeric_only=True))
        )
        X = X.fillna(X.median(numeric_only=True)).fillna(0.0)
        targets_df = targets_df.loc[X.index]

        return X, targets_df, horizon_specs

    # --- Main entrypoints ---

    def train(self) -> list[TrainingResult]:
        X, targets_df, horizons = self._prepare_dataset()
        fs_hash = feature_schema_hash(X.columns)
        train_start, train_end, holdout_start, holdout_end = _holdout_bounds(
            X, self._cfg.holdout_days
        )

        run_id = uuid.uuid4().hex
        results: list[TrainingResult] = []

        set_automl_context(
            slots=self._cfg.automl_slots,
            include=self._cfg.automl_include_transformers,
            exclude=self._cfg.automl_exclude_transformers,
        )

        with training_db.connect(self._cfg.postgres_dsn) as conn:
            training_db.insert_training_run(
                conn,
                run_id=run_id,
                status="running",
                config_snapshot=self._cfg.model_dump(mode="json"),
                tickers=self._cfg.tickers,
                families=list(FamilyRegistry.families()),
                horizons=self._cfg.horizons,
            )
            conn.commit()

            error: str | None = None
            try:
                variants = list(
                    FamilyRegistry.discover_all(
                        include=self._cfg.include_families,
                        exclude=self._cfg.exclude_families,
                        include_variants=self._cfg.include_variants,
                        exclude_variants=self._cfg.exclude_variants,
                    )
                )
                log.info(
                    "discovered model variants",
                    extra={
                        "n_variants": len(variants),
                        "n_horizons": len(horizons),
                        "n_rows": len(X),
                    },
                )

                non_positive_target = self._cfg.target_kind in (
                    "log_return",
                    "pct_return",
                )
                for family, variant, adapter_cls in variants:
                    if (
                        getattr(adapter_cls, "requires_positive_y", False)
                        and non_positive_target
                    ):
                        log.info(
                            "skipping variant: requires positive y",
                            extra={
                                "family": family,
                                "variant": variant,
                                "target_kind": self._cfg.target_kind,
                            },
                        )
                        continue
                    for hspec in horizons:
                        y = targets_df[hspec.target_column]
                        task = TrainingTask(
                            tickers=tuple(self._cfg.tickers),
                            pooled=self._cfg.pooled,
                            family=family,
                            variant=variant,
                            horizon=hspec,
                            cv_folds=self._cfg.cv_folds,
                            n_trials=self._cfg.optuna_n_trials,
                            timeout_sec=self._cfg.optuna_timeout_sec,
                            feature_schema_hash=fs_hash,
                            target_kind=self._cfg.target_kind,
                            target_strategy=self._cfg.target_strategy,
                            price_column=self._cfg.price_column,
                            train_start=train_start,
                            train_end=train_end,
                            holdout_start=holdout_start,
                            holdout_end=holdout_end,
                        )
                        try:
                            result = train_one(
                                task=task,
                                adapter_cls=adapter_cls,
                                X=X,
                                y=y,
                                cfg=self._cfg,
                                searcher=self._searcher,
                                artifact_store=self._artifact_store,
                                conn=conn,
                                run_id=run_id,
                            )
                            if result is not None:
                                results.append(result)
                        except Exception as exc:  # pragma: no cover - logged and continue
                            log.exception(
                                "training task failed",
                                extra={
                                    "family": family,
                                    "variant": variant,
                                    "horizon": hspec.h,
                                    "error": str(exc),
                                },
                            )
                            conn.rollback()
            except Exception as exc:
                error = str(exc)
                log.exception("orchestrator aborted")
                raise
            finally:
                training_db.finish_training_run(
                    conn,
                    run_id=run_id,
                    status="failed" if error else "success",
                    n_models=len(results),
                    error=error,
                )
                conn.commit()

        return results

    def list_models(
        self, ticker: str | None = None, family: str | None = None
    ) -> list[dict]:
        with training_db.connect(self._cfg.postgres_dsn) as conn:
            return training_db.list_trained_models(
                conn, ticker=ticker, family=family
            )
