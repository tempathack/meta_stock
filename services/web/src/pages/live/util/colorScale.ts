import { interpolateRgb } from "d3-interpolate";
import { scaleDiverging } from "d3-scale";

// Green-dominant diverging palette per user request: small positives saturate
// to vivid green quickly, while negatives need a real drop to look red.
// Negative endpoint is wider (-5%) than positive (+0.5%) so most intraday
// moves cluster on the green side of the scale.
export const PCT_DOMAIN_NEG = 0.05;
export const PCT_DOMAIN_POS = 0.005;
// Re-exported for backward compat with existing callers / tests.
export const PCT_DOMAIN = PCT_DOMAIN_POS;

const RED = "#dc2626";
const NEUTRAL = "#1f2937";
const GREEN = "#16a34a";
const BRIGHT_GREEN = "#22c55e";

// Custom interpolator: red → neutral charcoal → bright green, with a slight
// extra brightness boost on the deep-green end so positive moves "pop".
function greenDominant(t: number): string {
  if (t <= 0.5) return interpolateRgb(RED, NEUTRAL)(t * 2);
  if (t <= 0.85) return interpolateRgb(NEUTRAL, GREEN)((t - 0.5) / 0.35);
  return interpolateRgb(GREEN, BRIGHT_GREEN)((t - 0.85) / 0.15);
}

const scale = scaleDiverging<string>(greenDominant)
  .domain([-PCT_DOMAIN_NEG, 0, PCT_DOMAIN_POS])
  .clamp(true);

export function pctChangeColor(pct: number): string {
  return scale(pct);
}

export function readableTextColor(fillRgb: string): "black" | "white" {
  const m = fillRgb.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
  if (!m) return "white";
  const r = Number(m[1]);
  const g = Number(m[2]);
  const b = Number(m[3]);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.55 ? "black" : "white";
}
