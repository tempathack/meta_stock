import {
  Box,
  Button,
  Checkbox,
  HStack,
  NativeSelect,
  Popover,
  Portal,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useMemo, useState } from "react";
import {
  TA_KEYS_BY_CATEGORY,
  type TaCategory,
} from "../../lib/ta_manifest";
import { useSelectionStore } from "../../lib/stores/selection";

const CATEGORY_ORDER: TaCategory[] = [
  "Trend",
  "Momentum",
  "Volatility",
  "Volume",
  "Other",
];

/**
 * Two-dropdown TA picker:
 *   1. Category dropdown — single select (Trend / Momentum / …)
 *   2. Indicator dropdown — multi-select (Popover with a checkbox list
 *      inside, so it visually reads as a dropdown but lets the user pick
 *      any subset of indicators within the chosen category).
 *
 * The selected TAs persist in `useSelectionStore.taSelection` exactly as
 * before; only the input UX changed.
 */
export function TaPicker() {
  const [category, setCategory] = useState<TaCategory>("Trend");
  const taSelection = useSelectionStore((s) => s.taSelection);
  const toggleTa = useSelectionStore((s) => s.toggleTa);

  const indicatorKeys = useMemo(
    () => TA_KEYS_BY_CATEGORY[category],
    [category],
  );

  const selectedInCategory = useMemo(
    () => indicatorKeys.filter((k) => taSelection.has(k)),
    [indicatorKeys, taSelection],
  );

  const triggerLabel =
    selectedInCategory.length === 0
      ? "Select indicators…"
      : `${selectedInCategory.length} selected`;

  return (
    <HStack gap={3} align="center" flexWrap="wrap">
      <Text fontSize="sm" color="fg.muted">TA:</Text>
      <NativeSelect.Root width="160px" size="sm">
        <NativeSelect.Field
          value={category}
          onChange={(e) => setCategory(e.target.value as TaCategory)}
          aria-label="ta-category"
        >
          {CATEGORY_ORDER.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </NativeSelect.Field>
        <NativeSelect.Indicator />
      </NativeSelect.Root>
      <Popover.Root positioning={{ placement: "bottom-start" }}>
        <Popover.Trigger asChild>
          <Button size="sm" variant="outline" aria-label="ta-indicators">
            {triggerLabel}
          </Button>
        </Popover.Trigger>
        <Portal>
          <Popover.Positioner>
            <Popover.Content maxH="320px" overflowY="auto" minW="280px">
              <Popover.Body>
                <Stack gap={1}>
                  {indicatorKeys.length === 0 ? (
                    <Text fontSize="sm" color="fg.muted">
                      No indicators in this category
                    </Text>
                  ) : (
                    indicatorKeys.map((k) => (
                      <Checkbox.Root
                        key={k}
                        checked={taSelection.has(k)}
                        onCheckedChange={() => toggleTa(k)}
                        size="sm"
                      >
                        <Checkbox.HiddenInput aria-label={k} />
                        <Checkbox.Control />
                        <Checkbox.Label fontSize="xs" fontFamily="mono">
                          {k}
                        </Checkbox.Label>
                      </Checkbox.Root>
                    ))
                  )}
                </Stack>
              </Popover.Body>
            </Popover.Content>
          </Popover.Positioner>
        </Portal>
      </Popover.Root>
      {taSelection.size > 0 && (
        <Box flex="0 0 auto">
          <Text fontSize="xs" color="fg.muted">
            {taSelection.size} active across all categories
          </Text>
        </Box>
      )}
    </HStack>
  );
}
