import { Box, Grid, GridItem, HStack, Text } from "@chakra-ui/react";
import { useMemo } from "react";
import { ChartPanel } from "./ChartPanel";
import { LastUpdate } from "./LastUpdate";
import { Leaderboards } from "./Leaderboards";
import { Treemap } from "./Treemap";
import { useTreemapData } from "./useTreemapData";

export function LiveDataPage() {
  const { tiles, lastEventTs } = useTreemapData();
  const universe = useMemo(() => tiles.map((t) => t.ticker).sort(), [tiles]);

  return (
    <Grid
      h="100%"
      templateColumns={{ base: "1fr", lg: "1fr 320px" }}
      templateRows={{ base: "auto auto auto auto", lg: "40vh 1fr" }}
      gap={2}
      p={2}
    >
      <GridItem rowSpan={1} colSpan={1} minH={0} borderWidth="1px" borderRadius="md" p={2}>
        <HStack justify="space-between" mb={2}>
          <Text fontSize="sm" color="fg.muted">Universe: {tiles.length} tickers</Text>
          <LastUpdate ts={lastEventTs} />
        </HStack>
        <Box h="calc(100% - 28px)">
          <Treemap tiles={tiles} lastEventTs={lastEventTs} />
        </Box>
      </GridItem>
      <GridItem rowSpan={{ base: 1, lg: 2 }} colSpan={1} minH={0}>
        <Leaderboards />
      </GridItem>
      <GridItem rowSpan={1} colSpan={1} minH={0}>
        <ChartPanel universe={universe} />
      </GridItem>
    </Grid>
  );
}
