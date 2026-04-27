import type { TypedDocumentNode } from "urql";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "urql";
import {
  TopGapQuery,
  TopReturnZscoreQuery,
  TopVolumeSpikeQuery,
} from "../../lib/gql/operations";
import { useConnectionStore } from "../../lib/stores/connection";
import {
  applyScore,
  seedLeaderboard,
  type LeaderboardRow,
} from "./state/leaderboard";
import { useScoreStream } from "./useScoreStream";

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

  // Read from the shared scoreStream subscription mounted by <Leaderboards>.
  // Spec §4.3: one subscription per page, fanned out to three panels.
  const liveMsg = useScoreStream(rule);
  const lastAppliedRef = useRef<typeof liveMsg>(null);
  useEffect(() => {
    if (!liveMsg) return;
    if (liveMsg === lastAppliedRef.current) return;
    lastAppliedRef.current = liveMsg;
    if (liveMsg.rule !== rule) return;
    setRows((prev) => applyScore(prev, liveMsg, TOP_N));
    setLastEventTs(Date.now());
  }, [liveMsg, rule]);

  // Spec §4.4: on reconnect (reconnecting → live), re-run the seed query so
  // the leaderboard re-seeds whatever scores landed during the outage.
  const status = useConnectionStore((s) => s.status);
  const prevStatusRef = useRef(status);
  useEffect(() => {
    const prev = prevStatusRef.current;
    prevStatusRef.current = status;
    if (prev === "reconnecting" && status === "live") {
      refetch({ requestPolicy: "network-only" });
    }
  }, [status, refetch]);

  return {
    rows,
    fetching,
    ...(error !== undefined && { error: error as Error }),
    lastEventTs,
    refetchSeed: () => refetch({ requestPolicy: "network-only" }),
  };
}
