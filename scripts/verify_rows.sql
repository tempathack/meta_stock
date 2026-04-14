\set ON_ERROR_STOP on

\echo '=== Row counts ==='
SELECT 'intraday_bars'     AS tbl, count(*) AS rows, count(DISTINCT ticker) AS tickers FROM intraday_bars
UNION ALL
SELECT 'historical_bars',        count(*),           count(DISTINCT ticker)           FROM historical_bars
UNION ALL
SELECT 'fred_observations',      count(*),           count(DISTINCT indicator)        FROM fred_observations;

\echo '=== Latest historical bars ==='
SELECT ticker, ts::date AS bar_date, open, close, volume,
       round(momentum_rsi::numeric, 2) AS rsi,
       round(trend_macd::numeric, 2)  AS macd
FROM historical_bars
ORDER BY ts DESC
LIMIT 6;

\echo '=== Latest FRED observations ==='
SELECT indicator, obs_date, value
FROM fred_observations
ORDER BY obs_date DESC
LIMIT 6;

\echo '=== Assertions ==='
DO $$
DECLARE
  c_hist bigint; c_fred bigint; c_intra bigint;
BEGIN
  SELECT count(*) INTO c_hist  FROM historical_bars;
  SELECT count(*) INTO c_fred  FROM fred_observations;
  SELECT count(*) INTO c_intra FROM intraday_bars;
  RAISE NOTICE 'counts: historical=% fred=% intraday=%', c_hist, c_fred, c_intra;
  IF c_hist = 0 THEN
    RAISE EXCEPTION 'smoke failed: historical_bars is empty';
  END IF;
  IF c_fred = 0 THEN
    RAISE EXCEPTION 'smoke failed: fred_observations is empty';
  END IF;
  -- intraday is best-effort: yfinance 1m returns nothing on weekends.
  IF c_intra = 0 THEN
    RAISE WARNING 'intraday_bars is empty (expected on weekends / outside market hours)';
  END IF;
END $$;
