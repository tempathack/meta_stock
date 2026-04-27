import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useSubscription } from "urql";
import {
  IntradayBarsQuery,
  IntradayBarStreamSubscription,
} from "../../lib/gql/operations";
import { mergeBars, type ChartBar } from "./state/bars";

function startOfTodayUtcIso(): string {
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
  const seenTsRef = useRef<Set<string>>(new Set());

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

  useEffect(() => {
    if (!backfill?.intradayBars) return;
    setBars(backfill.intradayBars);
    seenTsRef.current = new Set(backfill.intradayBars.map((b) => b.ts));
    setLastEventTs(Date.now());
  }, [backfill]);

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
    seenTsRef.current.add(bar.ts);
    setLastEventTs(Date.now());
  }, [live, ticker]);

  useEffect(() => {
    setBars([]);
    seenTsRef.current = new Set();
  }, [ticker]);

  return {
    bars,
    fetching,
    ...(error !== undefined && { error: error as Error }),
    lastEventTs,
    refetchBackfill: () => refetch({ requestPolicy: "network-only" }),
  };
}
