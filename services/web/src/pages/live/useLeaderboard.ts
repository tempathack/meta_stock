import type { TypedDocumentNode } from "urql";
import { useEffect, useState } from "react";
import { useQuery, useSubscription } from "urql";
import {
  ScoreStreamSubscription,
  TopGapQuery,
  TopReturnZscoreQuery,
  TopVolumeSpikeQuery,
} from "../../lib/gql/operations";
import {
  applyScore,
  seedLeaderboard,
  type LeaderboardRow,
} from "./state/leaderboard";

export type LeaderboardRule = "return_zscore" | "volume_spike" | "gap";

const ruleConfig: Record<LeaderboardRule, { query: unknown; resultKey: string }> = {
  return_zscore: { query: TopReturnZscoreQuery, resultKey: "topReturnZscore" },
  volume_spike: { query: TopVolumeSpikeQuery, resultKey: "topVolumeSpike" },
  gap: { query: TopGapQuery, resultKey: "topGap" },
};

const TOP_N = 20;

export interface UseLeaderboardResult {
  rows: LeaderboardRow[];
  fetching: boolean;
  error?: Error;
  lastEventTs: number | null;
  refetchSeed: () => void;
}

export function useLeaderboard(rule: LeaderboardRule): UseLeaderboardResult {
  const [rows, setRows] = useState<LeaderboardRow[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);
  const cfg = ruleConfig[rule];

  const [{ data, fetching, error }, refetch] = useQuery<Record<string, LeaderboardRow[]>>({
    query: cfg.query as TypedDocumentNode<Record<string, LeaderboardRow[]>, { limit: number }>,
    variables: { limit: TOP_N },
  });

  useEffect(() => {
    const seedData = data?.[cfg.resultKey];
    if (!seedData) return;
    setRows(seedLeaderboard(seedData, TOP_N));
    setLastEventTs(Date.now());
  }, [data, cfg.resultKey]);

  const [{ data: live }] = useSubscription<{
    scoreStream: LeaderboardRow & { rule: string };
  }>(
    {
      query: ScoreStreamSubscription,
      variables: { tickers: null, rules: [rule] },
    },
    (_prev, next) => next,
  );

  useEffect(() => {
    const msg = live?.scoreStream;
    if (!msg) return;
    if (msg.rule !== rule) return;
    setRows((prev) => applyScore(prev, msg, TOP_N));
    setLastEventTs(Date.now());
  }, [live, rule]);

  return {
    rows,
    fetching,
    ...(error !== undefined && { error: error as unknown as Error }),
    lastEventTs,
    refetchSeed: () => refetch({ requestPolicy: "network-only" }),
  };
}
