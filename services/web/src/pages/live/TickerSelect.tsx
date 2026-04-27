import { NativeSelect } from "@chakra-ui/react";
import { useMemo } from "react";
import { useSelectionStore } from "../../lib/stores/selection";

export function TickerSelect({ universe }: { universe: string[] }) {
  const selectedTicker = useSelectionStore((s) => s.selectedTicker);
  const setSelectedTicker = useSelectionStore((s) => s.setSelectedTicker);

  const options = useMemo(() => {
    const set = new Set(universe);
    if (selectedTicker) set.add(selectedTicker);
    return Array.from(set).sort();
  }, [universe, selectedTicker]);

  return (
    <NativeSelect.Root width="180px" size="sm">
      <NativeSelect.Field
        value={selectedTicker ?? ""}
        onChange={(e) => setSelectedTicker(e.target.value || null)}
        aria-label="ticker-select"
      >
        <option value="">Select a ticker…</option>
        {options.map((t) => (
          <option key={t} value={t}>{t}</option>
        ))}
      </NativeSelect.Field>
      <NativeSelect.Indicator />
    </NativeSelect.Root>
  );
}
