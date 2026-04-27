import { ChakraProvider } from "@chakra-ui/react";
import type { ReactNode } from "react";
import { useMemo } from "react";
import { Provider as UrqlProvider } from "urql";
import { system } from "./theme";
import { createGqlClient } from "../lib/gql/client";

export function Providers({ children }: { children: ReactNode }) {
  const client = useMemo(() => createGqlClient(), []);
  return (
    <ChakraProvider value={system}>
      <UrqlProvider value={client}>{children}</UrqlProvider>
    </ChakraProvider>
  );
}
