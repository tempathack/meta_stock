import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useSubscription } from "urql";
import {
  IntradayBarsQuery,
  IntradayBarStreamSubscription,
} from "../../lib/gql/operations";
import { useConnectionStore } from "../../lib/stores/connection";
import { mergeBars, type ChartBar } from "./state/bars";

function startOfTodayUtcIso(): string {
  // NOTE: cutoff is captured per ticker change; sessions that cross UTC
  // midnight will keep using the pre-midnight cutoff until the user picks
  // a different ticker. Acceptable for US trading hours per spec §4.2.
  const d = new Date();
  return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())).toISOString();
}

export interface UseLiveBarsResult {
  bars: ChartBar[];
  fetching: boolean;
  error?: Error;
  lastEventTs: number | null;
  refetchBackfill: () => void;
}

export function useLiveBars(ticker: string | null): UseLiveBarsResult {
  const [bars, setBars] = useState<ChartBar[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);

  const variables = useMemo(
    () => ({
      tickers: ticker ? [ticker] : null,
      frm: startOfTodayUtcIso(),
      to: null,
      limit: 1000,
      offset: 0,
    }),
    [ticker],
  );

  const [{ data: backfill, fetching, error }, refetch] = useQuery<{
    intradayBars: ChartBar[];
  }>({
    query: IntradayBarsQuery,
    variables,
    pause: !ticker,
  });

  // Reset local state on ticker change BEFORE the new backfill effect runs.
  useEffect(() => {
    setBars([]);
  }, [ticker]);

  // Apply backfill, but only if it matches the current ticker (urql can briefly
  // serve a previous-ticker cached result during fast switches).
  useEffect(() => {
    if (!backfill?.intradayBars) return;
    if (
      ticker &&
      backfill.intradayBars.length > 0 &&
      backfill.intradayBars[0]?.ticker !== ticker
    ) {
      return;
    }
    setBars(backfill.intradayBars);
    setLastEventTs(Date.now());
  }, [backfill, ticker]);

  const [{ data: live }] = useSubscription<{ intradayBarStream: ChartBar }>(
    {
      query: IntradayBarStreamSubscription,
      variables: { tickers: ticker ? [ticker] : null },
      pause: !ticker,
    },
    (_prev, next) => next,
  );

  useEffect(() => {
    const bar = live?.intradayBarStream;
    if (!bar) return;
    if (ticker && bar.ticker !== ticker) return;
    setBars((prev) => mergeBars(prev, [bar]));
    setLastEventTs(Date.now());
  }, [live, ticker]);

  // Spec §4.4: on reconnect (reconnecting → live), re-run the backfill so
  // the chart re-seeds whatever bars arrived during the outage.
  const status = useConnectionStore((s) => s.status);
  const prevStatusRef = useRef(status);
  useEffect(() => {
    const prev = prevStatusRef.current;
    prevStatusRef.current = status;
    if (prev === "reconnecting" && status === "live" && ticker) {
      refetch({ requestPolicy: "network-only" });
    }
  }, [status, ticker, refetch]);

  return {
    bars,
    fetching,
    ...(error !== undefined && { error: error as Error }),
    lastEventTs,
    refetchBackfill: () => refetch({ requestPolicy: "network-only" }),
  };
}
