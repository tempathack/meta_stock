import { Alert, Box, Button, Flex, HStack, Spinner, Stack, Text } from "@chakra-ui/react";
import { useSelectionStore } from "../../lib/stores/selection";
import { ChartModeToggle } from "./ChartModeToggle";
import { LastUpdate } from "./LastUpdate";
import { LightweightChart } from "./LightweightChart";
import { TaPicker } from "./TaPicker";
import { TickerSelect } from "./TickerSelect";
import { useLiveBars } from "./useLiveBars";

export function ChartPanel({ universe }: { universe: string[] }) {
  const selectedTicker = useSelectionStore((s) => s.selectedTicker);
  const chartMode = useSelectionStore((s) => s.chartMode);
  const taSelection = useSelectionStore((s) => s.taSelection);
  const { bars, fetching, error, lastEventTs, refetchBackfill } = useLiveBars(selectedTicker);

  return (
    <Stack h="100%" gap={2} p={3} minH={0}>
      <HStack gap={3} flexWrap="wrap">
        <TickerSelect universe={universe} />
        <ChartModeToggle />
        <Box flex="1" />
        <LastUpdate ts={lastEventTs} />
      </HStack>
      <TaPicker />
      <Box flex="1" minH={0} position="relative">
        {!selectedTicker ? (
          <Flex h="100%" align="center" justify="center" color="fg.muted">
            Select a ticker to view bars
          </Flex>
        ) : error ? (
          <Alert.Root status="error">
            <Alert.Indicator />
            <Alert.Content>
              <Alert.Title>Failed to load backfill</Alert.Title>
              <Alert.Description>{error.message}</Alert.Description>
            </Alert.Content>
            <Button size="sm" onClick={refetchBackfill}>Retry</Button>
          </Alert.Root>
        ) : fetching && bars.length === 0 ? (
          <Flex h="100%" align="center" justify="center"><Spinner /></Flex>
        ) : bars.length === 0 ? (
          <Flex h="100%" direction="column" align="center" justify="center" gap={2}>
            <Text>No bars for {selectedTicker} today</Text>
            <Text fontSize="sm" color="fg.muted">Live updates will appear here when they arrive.</Text>
          </Flex>
        ) : (
          <LightweightChart bars={bars} mode={chartMode} taKeys={taSelection} />
        )}
      </Box>
    </Stack>
  );
}
