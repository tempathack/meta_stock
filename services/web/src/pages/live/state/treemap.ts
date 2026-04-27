export interface StreamBar {
  ticker: string;
  ts: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
}

export interface TickerLatest {
  sessionDay: string;
  sessionOpen: number;
  dollarVolumeSession: number;
  lastClose: number;
  lastBarTs: number;
}

export type TreemapState = ReadonlyMap<string, TickerLatest>;

export interface Tile {
  ticker: string;
  dollarVolumeSession: number;
  pctChange: number;
  lastBarTs: number;
}

export function initialTreemapState(): TreemapState {
  return new Map();
}

function utcDayKey(iso: string): string {
  // Normalize to UTC before slicing so a non-Z input (e.g. "...-05:00") still
  // buckets into the correct UTC session day. NaN inputs return "Invalid Date"
  // which the slice below handles deterministically.
  return new Date(iso).toISOString().slice(0, 10);
}

export function applyBar(state: TreemapState, bar: StreamBar): TreemapState {
  if (bar.close == null || bar.open == null || bar.volume == null) return state;
  if (bar.open === 0) return state;
  const tsMs = Date.parse(bar.ts);
  const day = utcDayKey(bar.ts);
  const existing = state.get(bar.ticker);
  const next = new Map(state);
  if (!existing || existing.sessionDay !== day) {
    next.set(bar.ticker, {
      sessionDay: day,
      sessionOpen: bar.open,
      dollarVolumeSession: bar.close * bar.volume,
      lastClose: bar.close,
      lastBarTs: tsMs,
    });
  } else {
    next.set(bar.ticker, {
      ...existing,
      dollarVolumeSession: existing.dollarVolumeSession + bar.close * bar.volume,
      lastClose: bar.close,
      lastBarTs: tsMs,
    });
  }
  return next;
}

export function toTiles(state: TreemapState): Tile[] {
  const out: Tile[] = [];
  for (const [ticker, v] of state) {
    if (v.dollarVolumeSession <= 0) continue;
    if (v.sessionOpen === 0) continue;
    out.push({
      ticker,
      dollarVolumeSession: v.dollarVolumeSession,
      pctChange: (v.lastClose - v.sessionOpen) / v.sessionOpen,
      lastBarTs: v.lastBarTs,
    });
  }
  return out;
}
