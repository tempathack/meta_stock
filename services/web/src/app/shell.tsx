import { Box, Flex, Heading, HStack } from "@chakra-ui/react";
import type { ReactNode } from "react";
import { ConnectionPill } from "../pages/live/ConnectionPill";
import { ErrorBoundary } from "./ErrorBoundary";

export function Shell({ children }: { children: ReactNode }) {
  return (
    <Flex direction="column" h="100vh">
      <Flex
        as="header"
        align="center"
        justify="space-between"
        px={4}
        h="56px"
        borderBottomWidth="1px"
      >
        <HStack gap={6}>
          <Heading size="md">stock-platform</Heading>
          <Box as="nav" color="fg.muted">Live Data</Box>
        </HStack>
        <ConnectionPill />
      </Flex>
      <Box flex="1" overflow="hidden">
        <ErrorBoundary>{children}</ErrorBoundary>
      </Box>
    </Flex>
  );
}
