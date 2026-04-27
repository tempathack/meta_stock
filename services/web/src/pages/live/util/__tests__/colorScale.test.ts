import { describe, expect, it } from "vitest";
import { pctChangeColor, PCT_DOMAIN_NEG, PCT_DOMAIN_POS } from "../colorScale";

describe("pctChangeColor (green-dominant diverging)", () => {
  it("clamps at the negative endpoint", () => {
    const at = pctChangeColor(-PCT_DOMAIN_NEG);
    const below = pctChangeColor(-2 * PCT_DOMAIN_NEG);
    expect(at).toBe(below);
  });
  it("clamps at the positive endpoint", () => {
    const at = pctChangeColor(PCT_DOMAIN_POS);
    const above = pctChangeColor(2 * PCT_DOMAIN_POS);
    expect(at).toBe(above);
  });
  it("returns an rgb string at 0", () => {
    expect(pctChangeColor(0)).toMatch(/^rgb\(/);
  });
  it("differs across the range", () => {
    const r = pctChangeColor(-PCT_DOMAIN_NEG);
    const m = pctChangeColor(0);
    const g = pctChangeColor(PCT_DOMAIN_POS);
    expect(new Set([r, m, g]).size).toBe(3);
  });
  it("is green-dominant: small positive ≥ 0.5% saturates to bright green", () => {
    const small = pctChangeColor(0.005);
    const huge = pctChangeColor(0.5);
    expect(small).toBe(huge);
  });
  it("any positive pct is on the green side of neutral", () => {
    const neutral = pctChangeColor(0);
    const pos = pctChangeColor(0.001);
    // Extract green channel — positive should have a higher green channel than neutral.
    const g = (s: string) => Number(s.match(/rgb\((\d+),\s*(\d+),/)?.[2] ?? 0);
    expect(g(pos)).toBeGreaterThan(g(neutral));
  });
});
