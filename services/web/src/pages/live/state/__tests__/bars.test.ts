import { describe, expect, it } from "vitest";
import { mergeBars, type ChartBar } from "../bars";

const b = (ts: string, close: number): ChartBar => ({
  ticker: "AAPL",
  ts,
  open: close, high: close, low: close, close, volume: 1, ta: {},
});

describe("mergeBars", () => {
  it("returns sorted union, ts-keyed dedup", () => {
    const out = mergeBars([b("2026-04-27T13:30Z", 1), b("2026-04-27T13:31Z", 2)], [
      b("2026-04-27T13:31Z", 999),
      b("2026-04-27T13:32Z", 3),
    ]);
    expect(out.map((x) => x.close)).toEqual([1, 999, 3]);
  });
  it("handles empty inputs", () => {
    expect(mergeBars([], [])).toEqual([]);
    expect(mergeBars([b("2026-04-27T13:30Z", 1)], [])).toHaveLength(1);
    expect(mergeBars([], [b("2026-04-27T13:30Z", 1)])).toHaveLength(1);
  });
  it("output is sorted ascending by ts", () => {
    const out = mergeBars([b("2026-04-27T13:32Z", 3)], [
      b("2026-04-27T13:30Z", 1),
      b("2026-04-27T13:31Z", 2),
    ]);
    expect(out.map((x) => x.ts)).toEqual([
      "2026-04-27T13:30Z",
      "2026-04-27T13:31Z",
      "2026-04-27T13:32Z",
    ]);
  });
});
