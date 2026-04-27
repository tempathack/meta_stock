import { Box } from "@chakra-ui/react";
import {
  ColorType,
  type IChartApi,
  type ISeriesApi,
  type Time,
  createChart,
} from "lightweight-charts";
import { useEffect, useMemo, useRef } from "react";
import type { ChartBar } from "./state/bars";
import { classifyTa } from "../../lib/ta_manifest";
import type { ChartMode } from "../../lib/stores/selection";

interface Props {
  bars: ChartBar[];
  mode: ChartMode;
  taKeys: ReadonlySet<string>;
}

/**
 * Thin React wrapper around lightweight-charts v4.
 *
 * NOTE: lightweight-charts 4.x uses the dedicated `addXxxSeries()` methods.
 * The v5 `chart.addSeries(SeriesDefinition, options)` form does not exist in
 * this version — each series type has its own method on IChartApi.
 */
export function LightweightChart({ bars, mode, taKeys }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const priceSeriesRef = useRef<
    ISeriesApi<"Line"> | ISeriesApi<"Area"> | ISeriesApi<"Candlestick"> | null
  >(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const taSeriesRef = useRef<Map<string, ISeriesApi<"Line">>>(new Map());

  const hasOscillator = useMemo(() => {
    for (const k of taKeys) if (classifyTa(k).kind === "oscillator") return true;
    return false;
  }, [taKeys]);

  // Mount chart once
  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#444",
      },
      timeScale: { timeVisible: true, secondsVisible: false },
      rightPriceScale: { scaleMargins: { top: 0.1, bottom: 0.3 } },
    });
    chartRef.current = chart;
    return () => {
      chart.remove();
      chartRef.current = null;
      priceSeriesRef.current = null;
      volumeSeriesRef.current = null;
      taSeriesRef.current.clear();
    };
  }, []);

  // Price series — swap on mode change
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    if (priceSeriesRef.current) {
      chart.removeSeries(priceSeriesRef.current);
      priceSeriesRef.current = null;
    }
    if (mode === "candle") {
      priceSeriesRef.current = chart.addCandlestickSeries();
    } else {
      priceSeriesRef.current = chart.addAreaSeries({
        lineColor: "#3B82F6",
        topColor: "rgba(59,130,246,0.4)",
        bottomColor: "rgba(59,130,246,0.0)",
      });
    }
  }, [mode]);

  // Volume pane — only when no oscillator is selected
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    if (volumeSeriesRef.current) {
      chart.removeSeries(volumeSeriesRef.current);
      volumeSeriesRef.current = null;
    }
    if (!hasOscillator) {
      const series = chart.addHistogramSeries({
        priceScaleId: "volume",
        priceFormat: { type: "volume" },
      });
      chart
        .priceScale("volume")
        .applyOptions({ scaleMargins: { top: 0.7, bottom: 0 } });
      volumeSeriesRef.current = series;
    }
  }, [hasOscillator]);

  // TA series — add/remove when selection changes
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const map = taSeriesRef.current;
    for (const [k, s] of map) {
      if (!taKeys.has(k)) {
        chart.removeSeries(s);
        map.delete(k);
      }
    }
    for (const k of taKeys) {
      if (map.has(k)) continue;
      const m = classifyTa(k);
      const opts =
        m.kind === "oscillator"
          ? { color: m.color, priceScaleId: "ta-osc", lineWidth: 1 as const }
          : { color: m.color, lineWidth: 1 as const };
      const series = chart.addLineSeries(opts);
      if (m.kind === "oscillator") {
        chart
          .priceScale("ta-osc")
          .applyOptions({ scaleMargins: { top: 0.7, bottom: 0 } });
      }
      map.set(k, series);
    }
  }, [taKeys]);

  // Data sync — runs on bars or mode change
  useEffect(() => {
    if (!priceSeriesRef.current) return;
    const candleData = bars
      .filter((b) => b.open != null && b.high != null && b.low != null && b.close != null)
      .map((b) => ({
        time: (Date.parse(b.ts) / 1000) as Time,
        open: b.open as number,
        high: b.high as number,
        low: b.low as number,
        close: b.close as number,
      }));
    const lineData = bars
      .filter((b) => b.close != null)
      .map((b) => ({ time: (Date.parse(b.ts) / 1000) as Time, value: b.close as number }));

    if (mode === "candle") {
      (priceSeriesRef.current as ISeriesApi<"Candlestick">).setData(candleData);
    } else {
      (priceSeriesRef.current as ISeriesApi<"Area">).setData(lineData);
    }

    if (volumeSeriesRef.current) {
      volumeSeriesRef.current.setData(
        bars
          .filter((b) => b.volume != null)
          .map((b) => ({
            time: (Date.parse(b.ts) / 1000) as Time,
            value: b.volume as number,
            color: (b.close ?? 0) >= (b.open ?? 0) ? "#2BB673" : "#E5484D",
          })),
      );
    }

    for (const [k, series] of taSeriesRef.current) {
      series.setData(
        bars
          .filter((b) => b.ta[k] != null)
          .map((b) => ({
            time: (Date.parse(b.ts) / 1000) as Time,
            value: b.ta[k] as number,
          })),
      );
    }
  }, [bars, mode]);

  return <Box ref={containerRef} h="100%" w="100%" />;
}
