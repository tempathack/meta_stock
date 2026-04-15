#!/usr/bin/env bash
# Train every registered model variant on N tickers.
#
# Usage:
#   tests/train_all_families.sh                          # defaults to AAPL, MSFT
#   tests/train_all_families.sh NVDA GOOGL               # 2 tickers
#   tests/train_all_families.sh AAPL MSFT NVDA GOOGL AMZN  # 5 tickers

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ "$#" -eq 0 ]; then
  set -- AAPL MSFT
fi

TICKERS_JSON="["
sep=""
for t in "$@"; do
  TICKERS_JSON+="${sep}\"${t}\""
  sep=","
done
TICKERS_JSON+="]"

export TRAINING_POSTGRES_DSN="${TRAINING_POSTGRES_DSN:-postgresql://stock:stock@localhost:5439/stock}"
export TRAINING_TICKERS="$TICKERS_JSON"
export TRAINING_LOOKBACK_DAYS=120
export TRAINING_HORIZONS='[1,7]'
export TRAINING_PRICE_COLUMN=adj_close
export TRAINING_TARGET_KIND=log_return
export TRAINING_TARGET_STRATEGY=direct
export TRAINING_POOLED=true

# All four families, every registered variant. Exclude a handful known to be
# slow or require multi-target y.
unset TRAINING_INCLUDE_FAMILIES
unset TRAINING_INCLUDE_VARIANTS
export TRAINING_EXCLUDE_VARIANTS='{
  "sklearn": [
    "MLPRegressor",
    "MultiTaskElasticNet","MultiTaskElasticNetCV",
    "MultiTaskLasso","MultiTaskLassoCV",
    "PLSRegression","PLSCanonical","CCA",
    "RadiusNeighborsRegressor"
  ]
}'

# Narrow AutoML so each trial stays fast.
export TRAINING_AUTOML_SLOTS='["scaler"]'
export TRAINING_AUTOML_EXCLUDE_TRANSFORMERS='{}'

export TRAINING_OPTUNA_N_TRIALS=3
export TRAINING_OPTUNA_TIMEOUT_SEC=180
export TRAINING_CV_FOLDS=2
export TRAINING_CV_INITIAL_WINDOW=40
export TRAINING_CV_STEP_LENGTH=5
export TRAINING_HOLDOUT_DAYS=10
export TRAINING_PREDICTION_LOG_N=5
export TRAINING_PREDICTION_LOG_ANCHOR=holdout_tail
export LOG_LEVEL=INFO

echo "=== training $TICKERS_JSON across all registered families ==="
python -m services.training.run list-families
python -m services.training.run train

echo ""
echo "=== recent trained models ==="
python -m services.training.run list-models
