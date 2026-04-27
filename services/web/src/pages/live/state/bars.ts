export interface ChartBar {
  ticker: string;
  ts: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
  ta: Record<string, number | null>;
}

/**
 * Merge two ChartBar arrays using ts as the dedup key.
 *
 * Incoming wins on collision via FULL-ROW replacement (not shallow merge).
 * Callers MUST ship the complete TA payload in incoming bars — the API
 * subscription resolver does this; every streamed IntradayBar carries the
 * full ta map. A shallow `{...existing, ...incoming}` is intentionally NOT
 * used because it would mask producer bugs that drop fields.
 *
 * Returns a new array sorted ascending by ts.
 */
export function mergeBars(existing: ChartBar[], incoming: ChartBar[]): ChartBar[] {
  const map = new Map<string, ChartBar>();
  for (const b of existing) map.set(b.ts, b);
  for (const b of incoming) map.set(b.ts, b);
  return Array.from(map.values()).sort((a, b) =>
    a.ts < b.ts ? -1 : a.ts > b.ts ? 1 : 0,
  );
}
