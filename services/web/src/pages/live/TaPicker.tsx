import { Box, Checkbox, Heading, SimpleGrid, Stack } from "@chakra-ui/react";
import { TA_KEYS_BY_CATEGORY, type TaCategory } from "../../lib/ta_manifest";
import { useSelectionStore } from "../../lib/stores/selection";

const CATEGORY_ORDER: TaCategory[] = ["Trend", "Momentum", "Volatility", "Volume", "Other"];

export function TaPicker() {
  const taSelection = useSelectionStore((s) => s.taSelection);
  const toggleTa = useSelectionStore((s) => s.toggleTa);

  return (
    <Stack gap={2} maxH="160px" overflowY="auto" borderWidth="1px" borderRadius="md" p={2}>
      {CATEGORY_ORDER.map((cat) => {
        const keys = TA_KEYS_BY_CATEGORY[cat];
        if (keys.length === 0) return null;
        return (
          <Box key={cat}>
            <Heading size="xs" mb={1}>{cat}</Heading>
            <SimpleGrid columns={{ base: 2, md: 4 }} gap={1}>
              {keys.map((k) => (
                <Checkbox.Root
                  key={k}
                  checked={taSelection.has(k)}
                  onCheckedChange={() => toggleTa(k)}
                  size="sm"
                >
                  <Checkbox.HiddenInput />
                  <Checkbox.Control />
                  <Checkbox.Label fontSize="xs" fontFamily="mono">{k}</Checkbox.Label>
                </Checkbox.Root>
              ))}
            </SimpleGrid>
          </Box>
        );
      })}
    </Stack>
  );
}
