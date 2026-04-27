import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export const SELECTION_STORAGE_KEY = "stockplatform.live.v1";

export type ChartMode = "line" | "candle";

export const TA_DEFAULTS: ReadonlyArray<string> = [
  "trend_sma_fast",
  "trend_ema_slow",
  "momentum_rsi",
];

interface SelectionState {
  selectedTicker: string | null;
  chartMode: ChartMode;
  taSelection: Set<string>;
  setSelectedTicker: (t: string | null) => void;
  setChartMode: (m: ChartMode) => void;
  toggleTa: (key: string) => void;
}

interface PersistedShape {
  selectedTicker: string | null;
  chartMode: ChartMode;
  taSelection: string[];
}

export const useSelectionStore = create<SelectionState>()(
  persist(
    (set) => ({
      selectedTicker: null,
      chartMode: "line",
      taSelection: new Set<string>(TA_DEFAULTS),
      setSelectedTicker: (t) => set({ selectedTicker: t }),
      setChartMode: (m) => set({ chartMode: m }),
      toggleTa: (key) =>
        set((s) => {
          const next = new Set(s.taSelection);
          if (next.has(key)) next.delete(key);
          else next.add(key);
          return { taSelection: next };
        }),
    }),
    {
      name: SELECTION_STORAGE_KEY,
      storage: createJSONStorage(() => localStorage, {
        reviver: (_key, value) => {
          if (
            value &&
            typeof value === "object" &&
            (value as { __set__?: boolean }).__set__ === true
          ) {
            return new Set((value as { values: unknown[] }).values);
          }
          return value;
        },
        replacer: (_key, value) =>
          value instanceof Set ? Array.from(value) : value,
      }),
      partialize: (s): PersistedShape => ({
        selectedTicker: s.selectedTicker,
        chartMode: s.chartMode,
        taSelection: Array.from(s.taSelection),
      }),
      merge: (persisted, current) => {
        const p = persisted as Partial<PersistedShape> | undefined;
        return {
          ...current,
          selectedTicker: p?.selectedTicker ?? current.selectedTicker,
          chartMode: p?.chartMode ?? current.chartMode,
          taSelection: new Set(p?.taSelection ?? Array.from(current.taSelection)),
        };
      },
    },
  ),
);
