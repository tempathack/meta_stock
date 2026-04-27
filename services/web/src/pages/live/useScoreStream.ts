import { useEffect, useRef, useState } from "react";
import { useSubscription } from "urql";
import { ScoreStreamSubscription } from "../../lib/gql/operations";
import type { LeaderboardRow } from "./state/leaderboard";

/**
 * Shared single subscription to scoreStream(rules: null) for the whole page.
 *
 * Spec §4.3: "The three panels share **one** underlying scoreStream subscription
 * (urql cache + filter), so we open one socket per page, not three." urql does
 * not auto-share operations across different `variables`, so this hook owns the
 * single subscription and exposes a per-rule message ref via useScoreStream(rule).
 *
 * Usage: a top-level component (Leaderboards) calls `useScoreStreamSource()` once
 * to mount the subscription. Each panel calls `useScoreStream(rule)` to read the
 * latest message tagged with that rule.
 *
 * Implementation: a tiny in-module pub-sub — the subscription resolver pushes
 * each message into a Map<rule, latest>, and subscriber components re-render via
 * useSyncExternalStore (here implemented manually with useState + listener Set).
 */

type Listener = () => void;
const listeners = new Set<Listener>();
const latestByRule = new Map<string, ScoreMessage>();

export interface ScoreMessage extends LeaderboardRow {
  rule: string;
}

function emit(): void {
  for (const l of listeners) l();
}

/**
 * Mount this once at the top of the page (e.g. in <Leaderboards/>) to start
 * the single scoreStream subscription. Returns nothing — consumers read via
 * `useScoreStream(rule)`.
 */
export function useScoreStreamSource(): void {
  const [{ data }] = useSubscription<{ scoreStream: ScoreMessage }>(
    {
      query: ScoreStreamSubscription,
      variables: { tickers: null, rules: null },
    },
    (_prev, next) => next,
  );

  useEffect(() => {
    const msg = data?.scoreStream;
    if (!msg) return;
    latestByRule.set(msg.rule, msg);
    emit();
  }, [data]);
}

/**
 * Subscribe to messages for a single rule. Returns the latest message or null.
 * Re-renders the calling component on every new message for `rule`.
 */
export function useScoreStream(rule: string): ScoreMessage | null {
  const [, setTick] = useState(0);
  const seenRef = useRef<ScoreMessage | null>(null);

  useEffect(() => {
    const listener: Listener = () => {
      const next = latestByRule.get(rule) ?? null;
      if (next !== seenRef.current) {
        seenRef.current = next;
        setTick((n) => n + 1);
      }
    };
    listeners.add(listener);
    // Prime in case messages arrived before mount.
    listener();
    return () => {
      listeners.delete(listener);
    };
  }, [rule]);

  return seenRef.current;
}
