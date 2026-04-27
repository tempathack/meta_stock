import { Button, ButtonGroup } from "@chakra-ui/react";
import { useSelectionStore, type ChartMode } from "../../lib/stores/selection";

export function ChartModeToggle() {
  const mode = useSelectionStore((s) => s.chartMode);
  const setMode = useSelectionStore((s) => s.setChartMode);
  const make = (m: ChartMode, label: string) => (
    <Button
      key={m}
      size="sm"
      variant={mode === m ? "solid" : "outline"}
      onClick={() => setMode(m)}
      aria-pressed={mode === m}
    >
      {label}
    </Button>
  );
  return <ButtonGroup attached>{make("line", "Line/Area")}{make("candle", "Candle")}</ButtonGroup>;
}
