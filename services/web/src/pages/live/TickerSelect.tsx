import { NativeSelect } from "@chakra-ui/react";
import { useMemo } from "react";
import { useQuery } from "urql";
import { AvailableTickersQuery } from "../../lib/gql/operations";
import { useSelectionStore } from "../../lib/stores/selection";

/**
 * Ticker dropdown.
 *
 * Universe is sourced from the API's `availableTickers` query (canonical
 * S&P 500 list from `services/common/tickers.py`). The streaming-universe
 * prop is merged in as a fallback so anything currently ticking but not in
 * the canonical list still shows up.
 */
export function TickerSelect({ universe: streamingUniverse }: { universe: string[] }) {
  const selectedTicker = useSelectionStore((s) => s.selectedTicker);
  const setSelectedTicker = useSelectionStore((s) => s.setSelectedTicker);

  const [{ data }] = useQuery<{ availableTickers: string[] }>({
    query: AvailableTickersQuery,
  });

  const options = useMemo(() => {
    const set = new Set<string>();
    for (const t of data?.availableTickers ?? []) set.add(t);
    for (const t of streamingUniverse) set.add(t);
    if (selectedTicker) set.add(selectedTicker);
    return Array.from(set).sort();
  }, [data?.availableTickers, streamingUniverse, selectedTicker]);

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
