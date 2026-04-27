import { describe, expect, it } from "vitest";
import { pctChangeColor, PCT_DOMAIN } from "../colorScale";

describe("pctChangeColor", () => {
  it("returns red at -PCT_DOMAIN and below (clamped)", () => {
    const at = pctChangeColor(-PCT_DOMAIN);
    const below = pctChangeColor(-2 * PCT_DOMAIN);
    expect(at).toBe(below);
  });
  it("returns green at +PCT_DOMAIN and above (clamped)", () => {
    const at = pctChangeColor(PCT_DOMAIN);
    const above = pctChangeColor(2 * PCT_DOMAIN);
    expect(at).toBe(above);
  });
  it("returns mid hue at 0", () => {
    const mid = pctChangeColor(0);
    expect(mid).toMatch(/^rgb\(/);
  });
  it("differs across the range", () => {
    const r = pctChangeColor(-PCT_DOMAIN);
    const m = pctChangeColor(0);
    const g = pctChangeColor(PCT_DOMAIN);
    expect(new Set([r, m, g]).size).toBe(3);
  });
});
