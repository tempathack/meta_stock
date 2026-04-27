import { interpolateRdYlGn } from "d3-scale-chromatic";
import { scaleDiverging } from "d3-scale";

export const PCT_DOMAIN = 0.05;

const scale = scaleDiverging<string>(interpolateRdYlGn)
  .domain([-PCT_DOMAIN, 0, PCT_DOMAIN])
  .clamp(true);

export function pctChangeColor(pct: number): string {
  return scale(pct);
}

export function readableTextColor(fillRgb: string): "black" | "white" {
  const m = fillRgb.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
  if (!m) return "black";
  const r = Number(m[1]);
  const g = Number(m[2]);
  const b = Number(m[3]);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.6 ? "black" : "white";
}
