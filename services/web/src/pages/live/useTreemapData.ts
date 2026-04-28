import { useEffect, useRef, useState } from "react";
import { useSubscription } from "urql";
import { IntradayBarStreamSubscription } from "../../lib/gql/operations";
import {
  applyBar,
  initialTreemapState,
  toTiles,
  type StreamBar,
  type Tile,
  type TreemapState,
} from "./state/treemap";

const COALESCE_MS = 250;
const TREEMAP_TOP_N = 50;

export function useTreemapData(): { tiles: Tile[]; lastEventTs: number | null } {
  const [tiles, setTiles] = useState<Tile[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);
  const stateRef = useRef<TreemapState>(initialTreemapState());
  const pendingRef = useRef<StreamBar[]>([]);
  const timerRef = useRef<number | null>(null);

  const [{ data }] = useSubscription<{ intradayBarStream: StreamBar }>({
    query: IntradayBarStreamSubscription,
    variables: { tickers: null },
  });

  useEffect(() => {
    return () => {
      if (timerRef.current != null) {
        window.clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const bar = data?.intradayBarStream;
    if (!bar) return;
    pendingRef.current.push(bar);
    if (timerRef.current == null) {
      timerRef.current = window.setTimeout(() => {
        for (const b of pendingRef.current) {
          stateRef.current = applyBar(stateRef.current, b);
        }
        pendingRef.current = [];
        // Cap to the top-N by dollar volume so the treemap stays readable
        // when the universe is the full S&P 500.
        const allTiles = toTiles(stateRef.current);
        allTiles.sort((a, b) => b.dollarVolumeSession - a.dollarVolumeSession);
        setTiles(allTiles.slice(0, TREEMAP_TOP_N));
        setLastEventTs(Date.now());
        timerRef.current = null;
      }, COALESCE_MS);
    }
  }, [data]);

  return { tiles, lastEventTs };
}
