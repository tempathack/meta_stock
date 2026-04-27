import { describe, expect, it } from "vitest";
import { applyScore, seedLeaderboard, type LeaderboardRow } from "../leaderboard";

const r = (ticker: string, value: number): LeaderboardRow => ({
  ticker,
  ts: "2026-04-27T13:30:00Z",
  value,
  absValue: Math.abs(value),
  context: null,
  updatedAt: "2026-04-27T13:30:00Z",
});

describe("leaderboard reducer", () => {
  it("seeds from initial query, sorts desc by absValue, truncates to 20", () => {
    const seeded = seedLeaderboard(
      Array.from({ length: 30 }, (_, i) => r(`T${i}`, i)),
      20,
    );
    expect(seeded).toHaveLength(20);
    expect(seeded[0]!.ticker).toBe("T29");
    expect(seeded[19]!.ticker).toBe("T10");
  });

  it("upserts by ticker on stream message", () => {
    let s = seedLeaderboard([r("AAPL", 1), r("MSFT", 2)], 20);
    s = applyScore(s, r("AAPL", 5), 20);
    expect(s.find((x) => x.ticker === "AAPL")?.absValue).toBe(5);
    expect(s).toHaveLength(2);
  });

  it("inserts a new ticker and truncates", () => {
    let s = seedLeaderboard(
      Array.from({ length: 20 }, (_, i) => r(`T${i}`, i + 1)),
      20,
    );
    s = applyScore(s, r("NEW", 999), 20);
    expect(s).toHaveLength(20);
    expect(s[0]!.ticker).toBe("NEW");
    expect(s.find((x) => x.ticker === "T0")).toBeUndefined();
  });
});
