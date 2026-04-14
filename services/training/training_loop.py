"""Single-task training driver: tune → refit → evaluate → persist → log predictions."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Sequence

import pandas as pd

from services.training import db as training_db
from services.training.base import (
    ArtifactStore,
    ModelAdapter,
    PredictionLogEntry,
    PredictionRow,
    TrainingResult,
    TrainingTask,
)
from services.training.data.splits import build_splitter
from services.training.evaluation import HoldoutEvaluator
from services.training.tuning import OptunaSearcher


log = logging.getLogger("training.loop")


def _slice_holdout(
    X: pd.DataFrame, y: pd.Series, holdout_days: int
) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Split along the (ticker, ts) index: holdout = last ``holdout_days`` of ts."""
    ts_level = X.index.get_level_values("ts")
    cutoff = ts_level.sort_values().unique()
    if len(cutoff) <= holdout_days:
        split_ts = cutoff[-1]
    else:
        split_ts = cutoff[-holdout_days]
    train_mask = X.index.get_level_values("ts") < split_ts
    test_mask = ~train_mask
    return X[train_mask], y[train_mask], X[test_mask], y[test_mask]


def _sample_prediction_log(
    model_id: str,
    X_holdout: pd.DataFrame,
    y_holdout: pd.Series,
    predictions: pd.Series,
    horizon: int,
    n: int,
    anchor: str,
) -> list[PredictionLogEntry]:
    if X_holdout.empty:
        return []

    # Align predictions onto the holdout index, filling from positional order
    # if sktime returned a mismatched index.
    if hasattr(predictions, "reindex"):
        aligned = predictions.reindex(X_holdout.index)
        if aligned.isna().all():
            aligned = pd.Series(
                predictions.to_numpy()[: len(X_holdout)], index=X_holdout.index
            )
    else:
        aligned = pd.Series(
            list(predictions)[: len(X_holdout)], index=X_holdout.index
        )

    if anchor == "holdout_head":
        picks = X_holdout.head(n)
    elif anchor == "forecast_future":
        picks = X_holdout.tail(n)
    else:  # holdout_tail
        picks = X_holdout.tail(n)

    entries: list[PredictionLogEntry] = []
    for step_index, (idx, _) in enumerate(picks.iterrows(), start=1):
        ticker, origin_ts = idx
        target_ts = origin_ts + pd.tseries.offsets.BDay(horizon)
        y_pred = aligned.loc[idx] if idx in aligned.index else None
        y_true = y_holdout.loc[idx] if idx in y_holdout.index else None
        entries.append(
            PredictionLogEntry(
                model_id=model_id,
                ticker=ticker,
                horizon=horizon,
                step_index=step_index,
                origin_ts=origin_ts.to_pydatetime(),
                target_ts=target_ts.to_pydatetime(),
                y_pred=float(y_pred) if y_pred is not None and pd.notna(y_pred) else float("nan"),
                y_true=float(y_true) if y_true is not None and pd.notna(y_true) else None,
            )
        )
    return entries


def _holdout_predictions(
    model_id: str,
    X_holdout: pd.DataFrame,
    y_holdout: pd.Series,
    predictions: pd.Series,
    horizon: int,
) -> list[PredictionRow]:
    if X_holdout.empty:
        return []
    if hasattr(predictions, "reindex"):
        aligned = predictions.reindex(X_holdout.index)
        if aligned.isna().all():
            aligned = pd.Series(
                predictions.to_numpy()[: len(X_holdout)], index=X_holdout.index
            )
    else:
        aligned = pd.Series(
            list(predictions)[: len(X_holdout)], index=X_holdout.index
        )
    rows: list[PredictionRow] = []
    for idx in X_holdout.index:
        ticker, origin_ts = idx
        target_ts = origin_ts + pd.tseries.offsets.BDay(horizon)
        y_pred = aligned.loc[idx] if idx in aligned.index else None
        if y_pred is None or pd.isna(y_pred):
            continue
        y_true = y_holdout.loc[idx] if idx in y_holdout.index else None
        rows.append(
            PredictionRow(
                model_id=model_id,
                ticker=ticker,
                origin_ts=origin_ts.to_pydatetime(),
                target_ts=target_ts.to_pydatetime(),
                horizon=horizon,
                y_pred=float(y_pred),
                y_true=float(y_true) if y_true is not None and pd.notna(y_true) else None,
            )
        )
    return rows


def train_one(
    *,
    task: TrainingTask,
    adapter_cls: type[ModelAdapter],
    X: pd.DataFrame,
    y: pd.Series,
    cfg,
    searcher: OptunaSearcher,
    artifact_store: ArtifactStore,
    conn,
    run_id: str | None,
    metrics_to_compute: Sequence[str] = ("rmse", "mae", "smape", "directional_accuracy"),
) -> TrainingResult | None:
    """Run the full per-task pipeline and persist results."""
    if y.isna().all():
        log.warning(
            "skipping task with all-NaN target",
            extra={
                "family": task.family,
                "variant": task.variant,
                "horizon": task.horizon.h,
            },
        )
        return None

    # Drop rows where target is NaN (target shift truncates each ticker).
    mask = ~y.isna()
    X_clean = X.loc[mask]
    y_clean = y.loc[mask]

    probe_adapter = adapter_cls()
    exog_ok = probe_adapter.supports_exogenous()
    X_fit = X_clean if exog_ok else None

    X_train, y_train, X_holdout, y_holdout = _slice_holdout(
        X_clean, y_clean, cfg.holdout_days
    )
    X_train_fit = X_train if exog_ok else None
    X_holdout_fit = X_holdout if exog_ok else None

    splitter = build_splitter(
        cfg.cv_splitter,
        folds=cfg.cv_folds,
        initial_window=cfg.cv_initial_window,
        step_length=cfg.cv_step_length,
    )

    study_name = (
        f"{task.family}.{task.variant}.{task.ticker_key}.h{task.horizon.h}."
        f"{task.feature_schema_hash[:8]}"
    )
    log.info(
        "starting optuna search",
        extra={
            "family": task.family,
            "variant": task.variant,
            "ticker_key": task.ticker_key,
            "horizon": task.horizon.h,
            "study_name": study_name,
            "n_trials": task.n_trials,
        },
    )
    best_params, study = searcher.search(
        adapter_cls,
        y_train,
        X_train_fit,
        splitter,
        n_trials=task.n_trials,
        timeout_sec=task.timeout_sec,
        metric=cfg.optuna_metric,
        direction=cfg.optuna_direction,
        study_name=study_name,
    )

    if best_params is None:
        import optuna.trial as _trial_mod
        failed = [
            t for t in study.trials if t.state == _trial_mod.TrialState.FAIL
        ]
        failure_reasons: dict[str, int] = {}
        for t in failed:
            raw = (t.user_attrs.get("fail_reason") or "").strip()
            lines = raw.splitlines()
            msg = lines[0][:160] if lines else "unknown"
            failure_reasons[msg] = failure_reasons.get(msg, 0) + 1
        log.warning(
            "no viable trial — skipping variant",
            extra={
                "family": task.family,
                "variant": task.variant,
                "horizon": task.horizon.h,
                "study_name": study_name,
                "n_trials_attempted": len(study.trials),
                "n_trials_failed": len(failed),
                "failure_reasons": failure_reasons,
            },
        )
        return None

    best_adapter = adapter_cls(best_params)
    best_adapter.fit(y_train, X_train_fit)

    evaluator = HoldoutEvaluator()
    metrics = evaluator.evaluate(
        best_adapter, y_holdout, X_holdout_fit, metrics_to_compute
    )

    # Reuse the existing model_id for this natural key if the row already exists;
    # otherwise generate a fresh uuid. The natural key is
    # (family, variant, ticker, horizon, feature_schema_hash, train_end), and
    # upsert_trained_model's ON CONFLICT clause intentionally does NOT overwrite
    # model_id — so we must discover the existing id before serialising
    # artifacts or linking runs, or the FK from training_run_models will break.
    existing_id = training_db.lookup_trained_model_id(
        conn,
        family=task.family,
        variant=task.variant,
        ticker=task.ticker_key,
        horizon=task.horizon.h,
        feature_schema_hash=task.feature_schema_hash,
        train_end=task.train_end,
    )
    model_id = existing_id or uuid.uuid4().hex
    uri_prefix = artifact_store.uri_for(
        task.family, task.ticker_key, model_id, task.horizon.h, ""
    ).rstrip("/")
    artifact_uri = best_adapter.serialize(artifact_store, uri_prefix)

    # Build ticker-resolved view of predictions for logging.
    holdout_preds = best_adapter.predict(
        X_holdout_fit, fh=list(range(1, len(y_holdout) + 1))
    )

    with conn.transaction():
        training_db.upsert_feature_schema(
            conn,
            feature_schema_hash=task.feature_schema_hash,
            columns=list(X.columns),
        )
        training_db.upsert_trained_model(
            conn,
            model_id=model_id,
            family=task.family,
            variant=task.variant,
            ticker=task.ticker_key,
            horizon=task.horizon.h,
            target_kind=task.target_kind,
            target_strategy=task.target_strategy,
            price_column=task.price_column,
            feature_schema_hash=task.feature_schema_hash,
            artifact_uri=artifact_uri,
            artifact_backend=artifact_store.backend,
            optuna_study_name=study_name,
            optuna_storage_url=searcher._storage_url,  # noqa: SLF001
            best_params=best_params,
            metrics=metrics,
            cv_folds=task.cv_folds,
            n_trials=task.n_trials,
            train_start=task.train_start,
            train_end=task.train_end,
            holdout_start=task.holdout_start,
            holdout_end=task.holdout_end,
        )

        if run_id is not None:
            training_db.link_run_model(conn, run_id=run_id, model_id=model_id)

    # Long-format log of N consecutive predictions per ticker.
    if cfg.prediction_log_n > 0:
        log_entries: list[PredictionLogEntry] = []
        for ticker, grp in X_holdout.groupby(level="ticker"):
            preds_for_ticker = (
                holdout_preds.loc[grp.index]
                if hasattr(holdout_preds, "loc")
                else pd.Series(
                    list(holdout_preds)[: len(grp)], index=grp.index
                )
            )
            log_entries.extend(
                _sample_prediction_log(
                    model_id=model_id,
                    X_holdout=grp,
                    y_holdout=y_holdout.loc[grp.index],
                    predictions=preds_for_ticker,
                    horizon=task.horizon.h,
                    n=cfg.prediction_log_n,
                    anchor=cfg.prediction_log_anchor,
                )
            )
        training_db.upsert_prediction_log(conn, log_entries)

    if cfg.write_predictions_after_train:
        rows = _holdout_predictions(
            model_id=model_id,
            X_holdout=X_holdout,
            y_holdout=y_holdout,
            predictions=holdout_preds,
            horizon=task.horizon.h,
        )
        training_db.upsert_predictions(conn, rows)

    conn.commit()
    log.info(
        "training complete",
        extra={
            "model_id": model_id,
            "family": task.family,
            "variant": task.variant,
            "horizon": task.horizon.h,
            "metrics": metrics,
        },
    )

    return TrainingResult(
        model_id=model_id,
        task=task,
        metrics=metrics,
        best_params=best_params,
        artifact_uri=artifact_uri,
        artifact_backend=artifact_store.backend,
        optuna_study_name=study_name,
        optuna_storage_url=searcher._storage_url,  # noqa: SLF001
        trained_at=datetime.now(timezone.utc),
    )
