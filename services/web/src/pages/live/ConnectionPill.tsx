import { Box, HStack, Text } from "@chakra-ui/react";
import { useEffect } from "react";
import { useConnectionStore } from "../../lib/stores/connection";

const meta = {
  live: { label: "Live", token: "statusLive", pulse: true },
  idle: { label: "Idle", token: "statusIdle", pulse: false },
  reconnecting: { label: "Reconnecting…", token: "statusReconnecting", pulse: false },
  disconnected: { label: "Disconnected", token: "statusDisconnected", pulse: false },
} as const;

export function ConnectionPill() {
  const status = useConnectionStore((s) => s.status);
  const evaluateIdle = useConnectionStore((s) => s.evaluateIdle);

  useEffect(() => {
    const t = setInterval(() => evaluateIdle(), 5_000);
    return () => clearInterval(t);
  }, [evaluateIdle]);

  const m = meta[status];
  return (
    <HStack
      gap={2}
      px={3}
      py={1}
      borderRadius="full"
      borderWidth="1px"
      borderColor="border.subtle"
      aria-label={`connection-${status}`}
    >
      <Box
        w="8px"
        h="8px"
        borderRadius="full"
        bg={m.token}
        {...(m.pulse && { animation: "pulse 1.6s ease-in-out infinite" })}
      />
      <Text fontSize="sm">{m.label}</Text>
    </HStack>
  );
}
