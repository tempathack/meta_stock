import {
  Client,
  cacheExchange,
  fetchExchange,
  subscriptionExchange,
} from "urql";
import { createClient as createWSClient } from "graphql-ws";
import { useConnectionStore } from "../stores/connection";

/**
 * Creates and returns a fully-configured urql Client with:
 * - cacheExchange for normalized caching
 * - fetchExchange for HTTP queries and mutations
 * - subscriptionExchange backed by a graphql-ws client with infinite retry
 *   and exponential backoff (capped at 5 s)
 *
 * The graphql-ws lifecycle callbacks wire into {@link useConnectionStore} so
 * that the UI connection indicator stays in sync.
 *
 * @throws {Error} if `VITE_GRAPHQL_HTTP_URL` or `VITE_GRAPHQL_WS_URL` are
 *   not set at build/runtime time.
 */
export function createGqlClient(): Client {
  const httpUrl = import.meta.env.VITE_GRAPHQL_HTTP_URL;
  const wsUrl = import.meta.env.VITE_GRAPHQL_WS_URL;
  if (!httpUrl) throw new Error("VITE_GRAPHQL_HTTP_URL is not set");
  if (!wsUrl) throw new Error("VITE_GRAPHQL_WS_URL is not set");

  const wsClient = createWSClient({
    url: wsUrl,
    retryAttempts: Number.POSITIVE_INFINITY,
    shouldRetry: () => true,
    retryWait: async (attempt) => {
      const ms = Math.min(250 * 2 ** attempt, 5_000);
      await new Promise((r) => setTimeout(r, ms));
    },
    on: {
      connecting: () => useConnectionStore.getState().setStatus("reconnecting"),
      connected: () => useConnectionStore.getState().recordEvent(),
      closed: () => useConnectionStore.getState().setStatus("reconnecting"),
      error: () => useConnectionStore.getState().setStatus("reconnecting"),
    },
  });

  return new Client({
    url: httpUrl,
    exchanges: [
      cacheExchange,
      fetchExchange,
      subscriptionExchange({
        forwardSubscription: (request) => ({
          subscribe: (sink) => ({
            unsubscribe: wsClient.subscribe(
              {
                query: request.query ?? "",
                // graphql-ws uses `string | null`; FetchBody has
                // `string | undefined` — coerce undefined → null.
                operationName: request.operationName ?? null,
                // graphql-ws uses `Record<string,unknown> | null`;
                // FetchBody has `Record<string,any> | undefined`.
                variables:
                  (request.variables as Record<string, unknown> | undefined) ??
                  null,
                extensions:
                  (request.extensions as
                    | Record<string, unknown>
                    | undefined) ?? null,
              },
              {
                next: (msg) => {
                  useConnectionStore.getState().recordEvent();
                  // graphql-ws and urql use compatible but distinct
                  // ExecutionResult shapes; the cast bridges the gap.
                  sink.next(
                    msg as unknown as Parameters<typeof sink.next>[0],
                  );
                },
                error: sink.error,
                complete: sink.complete,
              },
            ),
          }),
        }),
      }),
    ],
  });
}
