import { describe, expect, it } from "vitest";
import { applyBar, initialTreemapState, toTiles, type StreamBar } from "../treemap";

const bar = (over: Partial<StreamBar>): StreamBar => ({
  ticker: "AAPL",
  ts: "2026-04-27T13:30:00Z",
  open: 100, high: 101, low: 99, close: 100.5, volume: 1000,
  ...over,
});

describe("treemap reducer", () => {
  it("locks session open on first bar of session", () => {
    const s1 = applyBar(initialTreemapState(), bar({ open: 100, close: 100, volume: 1000 }));
    const s2 = applyBar(s1, bar({ ts: "2026-04-27T13:31:00Z", open: 200, close: 105, volume: 500 }));
    const t = toTiles(s2).find((x) => x.ticker === "AAPL")!;
    expect(t.pctChange).toBeCloseTo((105 - 100) / 100, 6);
  });

  it("accumulates dollar volume across bars", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ close: 100, volume: 10 }));
    s = applyBar(s, bar({ ts: "2026-04-27T13:31:00Z", close: 110, volume: 20 }));
    const t = toTiles(s).find((x) => x.ticker === "AAPL")!;
    expect(t.dollarVolumeSession).toBeCloseTo(100 * 10 + 110 * 20, 6);
  });

  it("starts a new session if ts crosses 00:00 UTC", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ ts: "2026-04-27T13:30:00Z", open: 100, close: 100, volume: 10 }));
    s = applyBar(s, bar({ ts: "2026-04-28T13:30:00Z", open: 200, close: 210, volume: 5 }));
    const t = toTiles(s).find((x) => x.ticker === "AAPL")!;
    expect(t.dollarVolumeSession).toBeCloseTo(210 * 5, 6);
    expect(t.pctChange).toBeCloseTo((210 - 200) / 200, 6);
  });

  it("excludes tickers whose dollarVolumeSession is 0", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ ticker: "ZERO", close: 0, volume: 0 }));
    const tiles = toTiles(s);
    expect(tiles.find((x) => x.ticker === "ZERO")).toBeUndefined();
  });

  it("rejects bars with open=0 to avoid permanent session-open lockout", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ ticker: "ZOPEN", open: 0, close: 100, volume: 10 }));
    expect(toTiles(s).find((x) => x.ticker === "ZOPEN")).toBeUndefined();
    // a later good bar should establish the session normally
    s = applyBar(s, bar({ ticker: "ZOPEN", ts: "2026-04-27T13:31:00Z", open: 50, close: 55, volume: 10 }));
    const t = toTiles(s).find((x) => x.ticker === "ZOPEN")!;
    expect(t.pctChange).toBeCloseTo((55 - 50) / 50, 6);
  });

  it("buckets non-Z timestamps into the correct UTC session day", () => {
    let s = initialTreemapState();
    // 23:30 in -05:00 == 04:30 UTC the next day
    s = applyBar(s, bar({ ticker: "TZX", ts: "2026-04-27T23:30:00-05:00", open: 100, close: 100, volume: 10 }));
    s = applyBar(s, bar({ ticker: "TZX", ts: "2026-04-28T05:00:00Z", open: 200, close: 210, volume: 5 }));
    const t = toTiles(s).find((x) => x.ticker === "TZX")!;
    // Both bars fall in UTC day 2026-04-28 → same session, accumulating volume.
    expect(t.dollarVolumeSession).toBeCloseTo(100 * 10 + 210 * 5, 6);
    expect(t.pctChange).toBeCloseTo((210 - 100) / 100, 6);
  });
});
