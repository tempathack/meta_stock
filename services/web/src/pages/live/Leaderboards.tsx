import { Stack } from "@chakra-ui/react";
import { LeaderboardPanel } from "./LeaderboardPanel";
import { useScoreStreamSource } from "./useScoreStream";

export function Leaderboards() {
  // Single shared scoreStream subscription for the whole sidebar (spec §4.3).
  useScoreStreamSource();
  return (
    <Stack h="100%" gap={2} p={2} minH={0}>
      <LeaderboardPanel rule="return_zscore" />
      <LeaderboardPanel rule="volume_spike" />
      <LeaderboardPanel rule="gap" />
    </Stack>
  );
}
