import { useMemo } from "react";
import {
  CartesianGrid,
  Line,
  LineChart as RLineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { classifyTa } from "../../lib/ta_manifest";
import type { ChartBar } from "./state/bars";

interface Props {
  bars: ChartBar[];
  taKeys: ReadonlySet<string>;
}

/**
 * Declarative live-bars chart.
 *
 * Replaced an earlier imperative lightweight-charts wrapper that hit a
 * "Value is null" race on series-type swaps. Recharts is fully declarative:
 * we hand it a flat data array and a list of <Line>s, and React reconciles
 * series additions/removals automatically.
 *
 * Each TA series renders as an extra line; oscillators that are far below
 * the price scale will compress visually but won't error. A second pane
 * for oscillators can be added later if needed.
 */
export function LineChart({ bars, taKeys }: Props) {
  const data = useMemo(() => {
    const taList = Array.from(taKeys);
    return bars.map((b) => {
      const row: Record<string, number | string | null> = {
        tsMs: Date.parse(b.ts),
        close: b.close,
      };
      for (const k of taList) {
        const v = b.ta?.[k];
        row[`ta_${k}`] = typeof v === "number" && Number.isFinite(v) ? v : null;
      }
      return row;
    });
  }, [bars, taKeys]);

  const taList = useMemo(() => Array.from(taKeys), [taKeys]);

  if (data.length === 0) return null;

  return (
    <ResponsiveContainer width="100%" height="100%">
      <RLineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
        <XAxis
          dataKey="tsMs"
          type="number"
          domain={["dataMin", "dataMax"]}
          tickFormatter={(v: number) =>
            new Date(v).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            })
          }
          stroke="#9CA3AF"
          fontSize={11}
        />
        <YAxis
          yAxisId="price"
          domain={["auto", "auto"]}
          stroke="#9CA3AF"
          fontSize={11}
          width={60}
        />
        <Tooltip
          contentStyle={{
            background: "#0b0e14",
            border: "1px solid #374151",
            color: "#e6edf3",
            fontSize: 12,
          }}
          labelFormatter={(v) =>
            typeof v === "number" ? new Date(v).toLocaleString() : ""
          }
          formatter={(value) =>
            typeof value === "number" ? value.toFixed(4) : String(value)
          }
        />
        <Line
          yAxisId="price"
          type="monotone"
          dataKey="close"
          name="close"
          stroke="#3B82F6"
          strokeWidth={2}
          dot={false}
          isAnimationActive={false}
          connectNulls
        />
        {taList.map((k) => (
          <Line
            key={k}
            yAxisId="price"
            type="monotone"
            dataKey={`ta_${k}`}
            name={k}
            stroke={classifyTa(k).color}
            strokeWidth={1}
            dot={false}
            isAnimationActive={false}
            connectNulls
          />
        ))}
      </RLineChart>
    </ResponsiveContainer>
  );
}
