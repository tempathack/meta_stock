import { Stack } from "@chakra-ui/react";
import { LeaderboardPanel } from "./LeaderboardPanel";

export function Leaderboards() {
  return (
    <Stack h="100%" gap={2} p={2} minH={0}>
      <LeaderboardPanel rule="return_zscore" />
      <LeaderboardPanel rule="volume_spike" />
      <LeaderboardPanel rule="gap" />
    </Stack>
  );
}
