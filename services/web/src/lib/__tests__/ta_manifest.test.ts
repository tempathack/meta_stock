import { describe, expect, it } from "vitest";
import { classifyTa, TA_MANIFEST } from "../ta_manifest";

describe("classifyTa", () => {
  it("returns manifest entry for known overlay key", () => {
    const c = classifyTa("trend_sma_fast");
    expect(c.kind).toBe("overlay");
    expect(c.category).toBe("Trend");
  });
  it("returns oscillator for momentum_rsi", () => {
    const c = classifyTa("momentum_rsi");
    expect(c.kind).toBe("oscillator");
    expect(c.category).toBe("Momentum");
  });
  it("returns Volatility category for bollinger", () => {
    const c = classifyTa("volatility_bbh");
    expect(c.category).toBe("Volatility");
  });
  it("falls back to Other/overlay/gray for unknown keys", () => {
    const c = classifyTa("zzz_unknown_indicator");
    expect(c.category).toBe("Other");
    expect(c.kind).toBe("overlay");
    expect(c.color).toBe("#9CA3AF");
  });
  it("manifest covers at least one of each category", () => {
    const cats = new Set(Object.values(TA_MANIFEST).map((x) => x.category));
    for (const c of ["Trend", "Momentum", "Volatility", "Volume"]) {
      expect(cats.has(c as never)).toBe(true);
    }
  });
});
