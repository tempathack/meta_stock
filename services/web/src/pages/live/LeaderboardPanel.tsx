import { Alert, Box, Button, Flex, Heading, HStack, Spinner, Stack, Text } from "@chakra-ui/react";
import { LastUpdate } from "./LastUpdate";
import { useLeaderboard, type LeaderboardRule } from "./useLeaderboard";

const ruleLabel: Record<LeaderboardRule, string> = {
  return_zscore: "Return Z-Score",
  volume_spike: "Volume Spike",
  gap: "Gap",
};

export function LeaderboardPanel({ rule }: { rule: LeaderboardRule }) {
  const { rows, fetching, error, lastEventTs, refetchSeed } = useLeaderboard(rule);

  return (
    <Stack flex="1" minH={0} p={2} borderWidth="1px" borderRadius="md" gap={1}>
      <HStack justify="space-between">
        <Heading size="sm">{ruleLabel[rule]}</Heading>
        <LastUpdate ts={lastEventTs} />
      </HStack>
      <Box flex="1" overflowY="auto" minH={0}>
        {error ? (
          <Alert.Root status="error">
            <Alert.Indicator />
            <Alert.Content>
              <Alert.Title>Failed to load</Alert.Title>
              <Alert.Description>{error.message}</Alert.Description>
            </Alert.Content>
            <Button size="xs" onClick={refetchSeed}>Retry</Button>
          </Alert.Root>
        ) : fetching && rows.length === 0 ? (
          <Flex p={4} justify="center"><Spinner size="sm" /></Flex>
        ) : rows.length === 0 ? (
          <Flex p={4} justify="center"><Text fontSize="sm" color="fg.muted">No scores yet</Text></Flex>
        ) : (
          rows.map((r, i) => (
            <HStack
              key={r.ticker}
              fontFamily="mono"
              fontSize="sm"
              px={2}
              py={1}
              _hover={{ bg: "bg.muted" }}
            >
              <Text w="24px" color="fg.muted">{i + 1}</Text>
              <Text w="56px" fontWeight={600}>{r.ticker}</Text>
              <Text flex="1" textAlign="right" color={r.value >= 0 ? "up.500" : "down.500"}>
                {r.value.toFixed(3)}
              </Text>
              <Text w="64px" textAlign="right" color="fg.muted">
                {r.absValue.toFixed(3)}
              </Text>
            </HStack>
          ))
        )}
      </Box>
    </Stack>
  );
}
