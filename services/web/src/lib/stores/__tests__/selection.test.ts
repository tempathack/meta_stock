import { beforeEach, describe, expect, it } from "vitest";
import { useSelectionStore, SELECTION_STORAGE_KEY } from "../selection";

describe("selectionStore", () => {
  beforeEach(() => {
    localStorage.clear();
    useSelectionStore.persist.clearStorage();
    useSelectionStore.setState(useSelectionStore.getInitialState(), true);
  });

  it("uses defaults on first load", () => {
    const s = useSelectionStore.getState();
    expect(s.selectedTicker).toBeNull();
    expect(s.chartMode).toBe("line");
    expect(s.taSelection).toEqual(new Set(["trend_sma_fast", "trend_ema_slow", "momentum_rsi"]));
  });

  it("persists Set across reload via JSON serializer", () => {
    useSelectionStore.getState().toggleTa("trend_macd");
    const raw = localStorage.getItem(SELECTION_STORAGE_KEY);
    expect(raw).toBeTruthy();
    const parsed = JSON.parse(raw!);
    // taSelection must serialize as a JSON array, not "{}"
    expect(Array.isArray(parsed.state.taSelection)).toBe(true);
    expect(parsed.state.taSelection).toContain("trend_macd");
  });

  it("toggleTa adds and removes", () => {
    const { toggleTa } = useSelectionStore.getState();
    toggleTa("volatility_atr");
    expect(useSelectionStore.getState().taSelection.has("volatility_atr")).toBe(true);
    toggleTa("volatility_atr");
    expect(useSelectionStore.getState().taSelection.has("volatility_atr")).toBe(false);
  });

  it("setSelectedTicker and setChartMode update state", () => {
    useSelectionStore.getState().setSelectedTicker("AAPL");
    useSelectionStore.getState().setChartMode("candle");
    const s = useSelectionStore.getState();
    expect(s.selectedTicker).toBe("AAPL");
    expect(s.chartMode).toBe("candle");
  });
});
