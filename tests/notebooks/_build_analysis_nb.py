"""One-shot generator for tests/notebooks/training_analysis.ipynb.

Run with `python tests/notebooks/_build_analysis_nb.py`. The notebook is
overwritten on every run so cells can be tweaked here and regenerated cleanly.
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

NB_PATH = Path(__file__).with_name("training_analysis.ipynb")

md = new_markdown_cell
code = new_code_cell


def build() -> nbf.NotebookNode:
    cells: list = []

    cells.append(md(
        """# Stock Platform — Training Pipeline Analysis

End-to-end sanity check for a `train_all_families.sh` run.

**What this notebook answers:**

1. Did the latest run complete cleanly, and what did it cover?
2. Is the feature data (`historical_bars`, `fred_observations`) there and dense?
3. How many models landed in `trained_models`, split by family / variant / ticker / horizon?
4. What do the `best_params` chosen by Optuna actually look like?
5. How do the models compare on holdout (`model_prediction_log`) — MAE / RMSE / directional accuracy?
6. Visual: predicted vs actual, residuals, per-model leaderboard.

Run top-to-bottom — every cell is self-contained SQL + pandas."""
    ))

    cells.append(md("## 0. Setup"))

    cells.append(code(
        """import os
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import psycopg2
from psycopg2.extras import RealDictCursor

sns.set_theme(style="whitegrid", context="talk")
pd.set_option("display.max_columns", 80)
pd.set_option("display.width", 200)

DSN = os.environ.get(
    "TRAINING_POSTGRES_DSN",
    "postgresql://stock:stock@localhost:5439/stock",
)


def q(sql: str, params: tuple | dict | None = None) -> pd.DataFrame:
    \"\"\"Run a SELECT and return a DataFrame. One connection per call keeps the notebook forgiving.\"\"\"
    with psycopg2.connect(DSN) as conn:
        return pd.read_sql(sql, conn, params=params)


print("DSN:", DSN)
print("Connected OK:", q("SELECT now() AS now").iloc[0]["now"])"""
    ))

    cells.append(md(
        """## 1. Database inventory — what tables + how much is in them

TimescaleDB splits hypertables (`historical_bars`, `intraday_bars`, `predictions`) into chunk
child tables under `_timescaledb_internal`. `pg_stat_user_tables.n_live_tup` on the parent is
always 0 for hypertables, so we do an actual `COUNT(*)` per public table and also sum the
size across the parent + all its chunks."""
    ))

    cells.append(code(
        """inventory_sql = '''
WITH tbls AS (
  SELECT table_name
  FROM information_schema.tables
  WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
),
sizes AS (
  SELECT t.table_name,
         pg_size_pretty(
           COALESCE(pg_total_relation_size(('public.' || t.table_name)::regclass), 0) +
           COALESCE((
             SELECT SUM(pg_total_relation_size(format('%I.%I', c.chunk_schema, c.chunk_name)::regclass))
             FROM timescaledb_information.chunks c
             WHERE c.hypertable_schema = 'public' AND c.hypertable_name = t.table_name
           ), 0)
         ) AS total_size
  FROM tbls t
),
counts AS (
  SELECT 'intraday_bars' AS table_name, COUNT(*)::bigint AS rows FROM intraday_bars UNION ALL
  SELECT 'historical_bars', COUNT(*) FROM historical_bars UNION ALL
  SELECT 'fred_observations', COUNT(*) FROM fred_observations UNION ALL
  SELECT 'trained_models', COUNT(*) FROM trained_models UNION ALL
  SELECT 'training_runs', COUNT(*) FROM training_runs UNION ALL
  SELECT 'training_run_models', COUNT(*) FROM training_run_models UNION ALL
  SELECT 'predictions', COUNT(*) FROM predictions UNION ALL
  SELECT 'feature_schemas', COUNT(*) FROM feature_schemas UNION ALL
  SELECT 'model_prediction_log', COUNT(*) FROM model_prediction_log
)
SELECT s.table_name, COALESCE(c.rows, 0) AS rows, s.total_size
FROM sizes s
LEFT JOIN counts c USING (table_name)
ORDER BY rows DESC
'''
inv = q(inventory_sql)
inv"""
    ))

    cells.append(md("## 2. Latest training run"))

    cells.append(code(
        """run = q('''
SELECT *
FROM training_runs
ORDER BY started_at DESC
LIMIT 1
''').iloc[0]
RUN_ID = run["run_id"]
print(f"run_id      : {RUN_ID}")
print(f"status      : {run['status']}")
print(f"started_at  : {run['started_at']}")
print(f"finished_at : {run['finished_at']}")
duration = (run["finished_at"] - run["started_at"]).total_seconds() if run["finished_at"] is not None else None
print(f"duration_s  : {duration}")
print(f"n_models    : {run['n_models_trained']}")
print(f"tickers     : {list(run['tickers'])}")
print(f"families    : {list(run['families'])}")
print(f"horizons    : {list(run['horizons'])}")
print(f"error       : {run['error']}")"""
    ))

    cells.append(code(
        """print("config_snapshot:")
print(json.dumps(run["config_snapshot"], indent=2, default=str)[:3000])"""
    ))

    cells.append(md(
        """## 3. Raw feature data sanity

These are the inputs the training service pulled from. Check density, date range, and whether every
run ticker actually had bars over the lookback window."""
    ))

    cells.append(code(
        """run_tickers = list(run["tickers"])
placeholders = ",".join(["%s"] * len(run_tickers))

bars_sql = f'''
SELECT ticker,
       COUNT(*)        AS n_rows,
       MIN(ts)::date   AS first_ts,
       MAX(ts)::date   AS last_ts,
       AVG(volume)     AS avg_volume,
       AVG(adj_close)  AS avg_adj_close
FROM historical_bars
WHERE ticker IN ({placeholders})
GROUP BY ticker
ORDER BY ticker
'''
bars_cov = q(bars_sql, tuple(run_tickers))
bars_cov"""
    ))

    cells.append(code(
        """fred_cov = q('''
SELECT indicator,
       COUNT(*)           AS n_obs,
       MIN(obs_date)      AS first_obs,
       MAX(obs_date)      AS last_obs
FROM fred_observations
GROUP BY indicator
ORDER BY n_obs DESC
LIMIT 15
''')
print(f"FRED indicators: {len(q('SELECT DISTINCT indicator FROM fred_observations'))}")
fred_cov"""
    ))

    cells.append(md("### Price curves for the run tickers"))

    cells.append(code(
        """price_sql = f'''
SELECT ticker, ts::date AS date, adj_close
FROM historical_bars
WHERE ticker IN ({placeholders})
ORDER BY ts
'''
prices = q(price_sql, tuple(run_tickers))
prices_wide = prices.pivot(index="date", columns="ticker", values="adj_close")

normed = prices_wide / prices_wide.iloc[0]
ax = normed.plot(figsize=(12, 5), linewidth=1.6)
ax.set_title("Normalized adj_close (=1.0 on first available day)")
ax.set_ylabel("relative level")
ax.set_xlabel("date")
ax.legend(loc="best", ncol=len(normed.columns))
plt.tight_layout()"""
    ))

    cells.append(code(
        """log_ret = np.log(prices_wide).diff().dropna(how="all")
log_ret.describe().T"""
    ))

    cells.append(md("## 4. Models persisted by this run"))

    cells.append(code(
        """models_sql = '''
SELECT tm.*
FROM trained_models tm
JOIN training_run_models trm ON trm.model_id = tm.model_id
WHERE trm.run_id = %(run_id)s
ORDER BY tm.family, tm.variant, tm.horizon
'''
models = q(models_sql, {"run_id": RUN_ID})
models["rmse"] = models["metrics"].apply(lambda m: m.get("rmse"))
models["mae"] = models["metrics"].apply(lambda m: m.get("mae"))
models["smape"] = models["metrics"].apply(lambda m: m.get("smape"))
models["directional_accuracy"] = models["metrics"].apply(lambda m: m.get("directional_accuracy"))

print(f"{len(models)} models bound to run {RUN_ID}")
models[["family", "variant", "ticker", "horizon", "rmse", "mae", "smape", "directional_accuracy"]].head(10)"""
    ))

    cells.append(code(
        """family_breakdown = (
    models.groupby(["family", "horizon"])
          .agg(n_models=("model_id", "count"),
               median_rmse=("rmse", "median"),
               median_mae=("mae", "median"),
               median_dir_acc=("directional_accuracy", "median"))
          .round(5)
          .reset_index()
)
family_breakdown"""
    ))

    cells.append(code(
        """fig, ax = plt.subplots(figsize=(12, 5))
sns.boxplot(data=models, x="family", y="rmse", hue="horizon", ax=ax)
ax.set_title("Holdout RMSE by family × horizon")
ax.set_ylabel("RMSE (log-return space)")
plt.tight_layout()"""
    ))

    cells.append(md("## 5. Optuna best_params — what did tuning pick?"))

    cells.append(code(
        """# best_params is nested: {"model": {...}, "pipeline": {"slot_choices": {...}, "slot_params": {...}}}
# Flatten it with dotted keys so every Optuna knob becomes a column.
def _flatten(obj, prefix=""):
    flat = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{prefix}.{k}" if prefix else k
            flat.update(_flatten(v, sub))
    else:
        flat[prefix] = obj
    return flat


def _row(r):
    out = {"model_id": r["model_id"], "family": r["family"], "variant": r["variant"],
           "horizon": r["horizon"], "rmse": r["rmse"]}
    out.update(_flatten(r["best_params"] or {}))
    return out


params_df = pd.DataFrame([_row(r) for _, r in models.iterrows()])
params_df.nsmallest(10, "rmse").dropna(axis=1, how="all")"""
    ))

    cells.append(code(
        """# Which scaler did Optuna pick most often?
scaler_col = "pipeline.slot_choices.scaler"
if scaler_col in params_df.columns:
    scaler_counts = params_df[scaler_col].value_counts(dropna=False)
    print(scaler_counts)
    fig, ax = plt.subplots(figsize=(8, 4))
    scaler_counts.plot.barh(ax=ax)
    ax.set_title("Scaler choice frequency across all tuned models")
    ax.set_xlabel("# models")
    plt.tight_layout()
else:
    print("No scaler column in best_params — the AutoML slot was not enabled.")"""
    ))

    cells.append(md(
        """## 6. Holdout predictions — model_prediction_log

`model_prediction_log` contains the walk-forward predictions made on the holdout window
(last `TRAINING_HOLDOUT_DAYS` trading days, one origin per `step_index`, projecting
`horizon` business-days ahead). `residual = y_true - y_pred` is a generated column."""
    ))

    cells.append(code(
        """pred_sql = '''
SELECT mpl.model_id,
       tm.family, tm.variant, tm.horizon, tm.ticker AS model_ticker,
       mpl.ticker, mpl.step_index, mpl.origin_ts, mpl.target_ts,
       mpl.y_pred, mpl.y_true, mpl.residual
FROM model_prediction_log mpl
JOIN trained_models tm USING (model_id)
JOIN training_run_models trm ON trm.model_id = tm.model_id
WHERE trm.run_id = %(run_id)s
ORDER BY tm.family, tm.variant, mpl.ticker, mpl.horizon, mpl.step_index
'''
preds = q(pred_sql, {"run_id": RUN_ID})
print(f"{len(preds)} prediction rows across {preds['model_id'].nunique()} models / {preds['ticker'].nunique()} tickers")
preds.head()"""
    ))

    cells.append(code(
        """# True holdout error per model (re-computed from the log — should match metrics.rmse roughly)
def _agg(df):
    resid = df["residual"].dropna()
    if len(resid) == 0:
        return pd.Series({"n": 0, "rmse": np.nan, "mae": np.nan, "dir_acc": np.nan})
    rmse = float(np.sqrt((resid ** 2).mean()))
    mae = float(resid.abs().mean())
    sign_match = np.sign(df["y_pred"]) == np.sign(df["y_true"])
    dir_acc = float(sign_match.mean())
    return pd.Series({"n": len(df), "rmse": rmse, "mae": mae, "dir_acc": dir_acc})


per_model = (
    preds.groupby(["family", "variant", "horizon", "model_id"])
         .apply(_agg)
         .reset_index()
         .sort_values("rmse")
)
per_model.head(15)"""
    ))

    cells.append(md("### Leaderboard per horizon"))

    cells.append(code(
        """for h in sorted(per_model["horizon"].unique()):
    print(f"--- horizon = {h} ---")
    top = per_model[per_model["horizon"] == h].nsmallest(8, "rmse")
    print(top[["family", "variant", "n", "rmse", "mae", "dir_acc"]].to_string(index=False))
    print()"""
    ))

    cells.append(md("### Residual distribution by family"))

    cells.append(code(
        """fig, axes = plt.subplots(1, len(preds["horizon"].unique()), figsize=(14, 5), sharey=True)
if len(preds["horizon"].unique()) == 1:
    axes = [axes]
for ax, h in zip(axes, sorted(preds["horizon"].unique())):
    sub = preds[preds["horizon"] == h]
    sns.violinplot(data=sub, x="family", y="residual", ax=ax, inner="quartile", cut=0)
    ax.axhline(0, color="k", linestyle="--", linewidth=1)
    ax.set_title(f"residuals, h={h}")
    ax.set_ylabel("y_true - y_pred (log-return)")
plt.tight_layout()"""
    ))

    cells.append(md("## 7. Predicted vs actual — top model per horizon, per ticker"))

    cells.append(code(
        """def _plot_pred_vs_actual(df, title):
    fig, ax = plt.subplots(figsize=(12, 4))
    for t, g in df.groupby("ticker"):
        g = g.sort_values("target_ts")
        ax.plot(g["target_ts"], g["y_true"], marker="o", linestyle="-", label=f"{t} actual", alpha=0.7)
        ax.plot(g["target_ts"], g["y_pred"], marker="x", linestyle="--", label=f"{t} pred", alpha=0.9)
    ax.axhline(0, color="k", linewidth=0.8)
    ax.set_title(title)
    ax.set_ylabel("log-return")
    ax.legend(ncol=2, fontsize=8)
    plt.tight_layout()


for h in sorted(per_model["horizon"].unique()):
    best_id = per_model[per_model["horizon"] == h].iloc[0]["model_id"]
    best_row = per_model[per_model["model_id"] == best_id].iloc[0]
    title = f"h={h}  best={best_row['family']}/{best_row['variant']}  rmse={best_row['rmse']:.4f}  dir_acc={best_row['dir_acc']:.2f}"
    _plot_pred_vs_actual(preds[preds["model_id"] == best_id], title)"""
    ))

    cells.append(md("### Scatter: predicted vs actual across all models (calibration)"))

    cells.append(code(
        """fig, axes = plt.subplots(1, len(sorted(preds["horizon"].unique())), figsize=(12, 5))
if len(sorted(preds["horizon"].unique())) == 1:
    axes = [axes]
for ax, h in zip(axes, sorted(preds["horizon"].unique())):
    sub = preds[preds["horizon"] == h].dropna(subset=["y_true"])
    sns.scatterplot(data=sub, x="y_true", y="y_pred", hue="family", alpha=0.5, ax=ax, s=18)
    lim = max(sub["y_true"].abs().max(), sub["y_pred"].abs().max())
    ax.plot([-lim, lim], [-lim, lim], "k--", linewidth=1)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_title(f"h={h}: pred vs actual")
plt.tight_layout()"""
    ))

    cells.append(md("## 8. Per-ticker performance of the winning model"))

    cells.append(code(
        """best_by_h = (per_model.sort_values("rmse")
                          .groupby("horizon", as_index=False)
                          .first()[["horizon", "model_id", "family", "variant"]])
best_by_h"""
    ))

    cells.append(code(
        """rows = []
for _, r in best_by_h.iterrows():
    sub = preds[preds["model_id"] == r["model_id"]]
    for t, g in sub.groupby("ticker"):
        g = g.dropna(subset=["y_true"])
        if len(g) == 0:
            continue
        rmse = float(np.sqrt((g["residual"] ** 2).mean()))
        mae = float(g["residual"].abs().mean())
        dir_acc = float((np.sign(g["y_pred"]) == np.sign(g["y_true"])).mean())
        rows.append({"horizon": r["horizon"],
                     "family": r["family"], "variant": r["variant"],
                     "ticker": t, "n": len(g),
                     "rmse": rmse, "mae": mae, "dir_acc": dir_acc})
per_ticker = pd.DataFrame(rows).sort_values(["horizon", "rmse"])
per_ticker"""
    ))

    cells.append(md(
        """## 9. Sanity checklist

| Check | What to confirm |
| --- | --- |
| Run row exists | §2 shows `status = success` and non-null `finished_at`. |
| Coverage | §3: every requested ticker has ≥ lookback - some buffer rows of bars. |
| Models persisted | §4: `len(models)` matches `run.n_models_trained`. |
| Optuna tuned | §5: `best_params` populated, scaler choices vary. |
| Holdout logged | §6: `preds` has `HOLDOUT_DAYS × n_tickers × n_models` approximate row count with non-null `y_true`. |
| Residuals centered | §6 violin is roughly zero-mean for winning models. |
| Direction beats 50% | §6/§7: best directional accuracy > 0.5 for at least one horizon. |
| Calibration plot | §7 scatter clusters near the 45° line for winners. |

If any of the above is off, check `training_runs.error`, the Optuna SQLite study
(`artifacts/optuna/...`) and the JSON logs written while `train_all_families.sh` ran."""
    ))

    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.metadata["language_info"] = {"name": "python"}
    return nb


def main() -> None:
    nb = build()
    with NB_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"wrote {NB_PATH} ({NB_PATH.stat().st_size} bytes, {len(nb.cells)} cells)")


if __name__ == "__main__":
    main()
