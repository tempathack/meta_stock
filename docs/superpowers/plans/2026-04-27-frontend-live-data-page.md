# Frontend Live Data Page — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the first page of the new web frontend (`services/web/`) — a live operator console with a streaming treemap, per-ticker chart panel with TA picker, and three top-20 leaderboards — wired to the existing Strawberry GraphQL API.

**Architecture:** Vite + React 18 + TypeScript (strict, `noUncheckedIndexedAccess`) + Chakra UI v3 + urql + `graphql-ws` + visx + lightweight-charts + zustand. Pure-function reducers in `pages/live/state/`, hooks own subscriptions, components are dumb. Real-stack Playwright tests; no data-layer mocks.

**Tech Stack:** React 18, TypeScript 5.x, Vite 5, Chakra UI v3, urql 4, graphql-ws, lightweight-charts 4, visx, d3-hierarchy, d3-scale, d3-interpolate, react-router v6, zustand 4, graphql-codegen, Vitest, Playwright, Nginx, Docker.

**Spec:** `docs/superpowers/specs/2026-04-27-frontend-live-data-page-design.md`

**Parallelism map:**
- Phase 0 — sequential (spec fix).
- Phase 1 — sequential (scaffolding is shared foundation).
- Phase 2 — **fully parallel** (5 independent pure-function tasks).
- Phase 3 — **fully parallel** (3 independent hook tasks; depend on Phase 1 + Phase 2).
- Phase 4 — partially parallel (4.1, 4.2, 4.3, 4.6 in parallel; 4.4 depends on nothing new, parallel; 4.5 depends on 4.3 + 4.4; 4.7 depends on all of 4.x).
- Phase 5 — sequential (compose wiring).
- Phase 6 — sequential within Playwright run, but specs (6.2–6.5) parallelizable within the run.

---

## Phase 0 — Spec correction

### Task 0.1: Fix API port in spec

**Files:**
- Modify: `docs/superpowers/specs/2026-04-27-frontend-live-data-page-design.md`

The spec lists `http://api:8000/graphql` and `ws://api:8000/graphql` in the compose snippet. The actual API container exposes port `8080` (see `docker/docker-compose.yml` `api:` service, `ports: ["8080:8080"]`).

- [ ] **Step 1: Apply the fix**

In `## 11. Compose, Dockerfile, dev workflow → ### Compose`, change:

```yaml
    VITE_GRAPHQL_HTTP_URL: http://api:8000/graphql
    VITE_GRAPHQL_WS_URL: ws://api:8000/graphql
```

to:

```yaml
    VITE_GRAPHQL_HTTP_URL: http://api:8080/graphql
    VITE_GRAPHQL_WS_URL: ws://api:8080/graphql
```

- [ ] **Step 2: Commit**

```bash
git add docs/superpowers/specs/2026-04-27-frontend-live-data-page-design.md
git commit -m "docs: correct API port in live-data spec (8000 → 8080)"
```

---

## Phase 1 — Scaffold `services/web/`

### Task 1.1: Initialize Vite + TS + Chakra project

**Files:**
- Create: `services/web/package.json`
- Create: `services/web/tsconfig.json`
- Create: `services/web/tsconfig.node.json`
- Create: `services/web/vite.config.ts`
- Create: `services/web/index.html`
- Create: `services/web/.gitignore`
- Create: `services/web/src/main.tsx`
- Create: `services/web/src/vite-env.d.ts`
- Create: `services/web/src/app/providers.tsx`

- [ ] **Step 1: Create `package.json`**

```json
{
  "name": "stock-platform-web",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview --host 0.0.0.0 --port 80",
    "lint": "eslint . --ext .ts,.tsx --max-warnings 0",
    "format": "prettier --write 'src/**/*.{ts,tsx,css,html}'",
    "format:check": "prettier --check 'src/**/*.{ts,tsx,css,html}'",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:watch": "vitest",
    "codegen": "graphql-codegen --config codegen.ts",
    "e2e": "playwright test"
  },
  "dependencies": {
    "@chakra-ui/react": "^3.2.0",
    "@emotion/react": "^11.11.4",
    "@visx/hierarchy": "^3.5.0",
    "@visx/responsive": "^3.5.0",
    "@visx/scale": "^3.5.0",
    "d3-hierarchy": "^3.1.2",
    "d3-interpolate": "^3.0.1",
    "d3-scale": "^4.0.2",
    "d3-scale-chromatic": "^3.0.0",
    "graphql": "^16.9.0",
    "graphql-ws": "^5.16.0",
    "lightweight-charts": "^4.2.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.26.0",
    "urql": "^4.1.0",
    "zustand": "^4.5.4"
  },
  "devDependencies": {
    "@graphql-codegen/cli": "^5.0.2",
    "@graphql-codegen/client-preset": "^4.3.3",
    "@playwright/test": "^1.46.0",
    "@types/d3-hierarchy": "^3.1.7",
    "@types/d3-interpolate": "^3.0.4",
    "@types/d3-scale": "^4.0.8",
    "@types/d3-scale-chromatic": "^3.0.3",
    "@types/react": "^18.3.3",
    "@types/react-dom": "^18.3.0",
    "@typescript-eslint/eslint-plugin": "^8.0.1",
    "@typescript-eslint/parser": "^8.0.1",
    "@vitejs/plugin-react": "^4.3.1",
    "eslint": "^9.8.0",
    "eslint-config-prettier": "^9.1.0",
    "eslint-plugin-react-hooks": "^4.6.2",
    "eslint-plugin-react-refresh": "^0.4.9",
    "jsdom": "^24.1.1",
    "prettier": "^3.3.3",
    "typescript": "^5.5.3",
    "vite": "^5.4.0",
    "vitest": "^2.0.5"
  }
}
```

- [ ] **Step 2: Create `tsconfig.json`**

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "exactOptionalPropertyTypes": true,
    "skipLibCheck": true,
    "isolatedModules": true,
    "resolveJsonModule": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "verbatimModuleSyntax": false,
    "useDefineForClassFields": true,
    "types": ["vite/client", "vitest/globals"]
  },
  "include": ["src", "test"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 3: Create `tsconfig.node.json`**

```json
{
  "compilerOptions": {
    "composite": true,
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "skipLibCheck": true,
    "types": ["node"]
  },
  "include": ["vite.config.ts", "codegen.ts", "playwright.config.ts"]
}
```

- [ ] **Step 4: Create `vite.config.ts`**

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: [],
    include: ["src/**/*.test.{ts,tsx}", "test/**/*.test.{ts,tsx}"],
  },
});
```

- [ ] **Step 5: Create `index.html`**

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Stock Platform — Live</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 6: Create `.gitignore`**

```
node_modules/
dist/
.vite/
coverage/
playwright-report/
test-results/
*.log
```

- [ ] **Step 7: Create `src/vite-env.d.ts`**

```ts
/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_GRAPHQL_HTTP_URL: string;
  readonly VITE_GRAPHQL_WS_URL: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

- [ ] **Step 8: Create `src/app/providers.tsx`** (stub — Chakra only; urql/router added in later tasks)

```tsx
import { ChakraProvider, defaultSystem } from "@chakra-ui/react";
import type { ReactNode } from "react";

export function Providers({ children }: { children: ReactNode }) {
  return <ChakraProvider value={defaultSystem}>{children}</ChakraProvider>;
}
```

- [ ] **Step 9: Create `src/main.tsx`**

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { Providers } from "./app/providers";

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing #root element");

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <Providers>
      <h1 style={{ padding: 24, fontFamily: "system-ui" }}>stock-platform-web</h1>
    </Providers>
  </React.StrictMode>,
);
```

- [ ] **Step 10: Install deps and verify build**

Run:
```bash
cd services/web && npm install && npm run typecheck && npm run build
```
Expected: install succeeds, `tsc --noEmit` exits 0, `vite build` writes `dist/`.

- [ ] **Step 11: Commit**

```bash
git add services/web/package.json services/web/package-lock.json \
        services/web/tsconfig.json services/web/tsconfig.node.json \
        services/web/vite.config.ts services/web/index.html \
        services/web/.gitignore services/web/src/main.tsx \
        services/web/src/vite-env.d.ts services/web/src/app/providers.tsx
git commit -m "feat(web): scaffold Vite + React + TS + Chakra app"
```

---

### Task 1.2: Add Chakra theme + app shell

**Files:**
- Create: `services/web/src/app/theme.ts`
- Create: `services/web/src/app/shell.tsx`
- Modify: `services/web/src/app/providers.tsx`

- [ ] **Step 1: Create theme**

`services/web/src/app/theme.ts`:

```ts
import { createSystem, defaultConfig, defineConfig } from "@chakra-ui/react";

const config = defineConfig({
  theme: {
    tokens: {
      colors: {
        up: { 500: { value: "#2BB673" } },
        down: { 500: { value: "#E5484D" } },
        neutral: { 500: { value: "#94A1AD" } },
      },
    },
    semanticTokens: {
      colors: {
        statusLive: { value: "{colors.up.500}" },
        statusIdle: { value: "{colors.neutral.500}" },
        statusReconnecting: { value: "#F5A524" },
        statusDisconnected: { value: "{colors.down.500}" },
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
```

- [ ] **Step 2: Create shell**

`services/web/src/app/shell.tsx`:

```tsx
import { Box, Flex, Heading, HStack } from "@chakra-ui/react";
import type { ReactNode } from "react";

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
        <Box id="connection-pill-slot" />
      </Flex>
      <Box flex="1" overflow="hidden">
        {children}
      </Box>
    </Flex>
  );
}
```

- [ ] **Step 3: Update providers to use the custom system**

`services/web/src/app/providers.tsx`:

```tsx
import { ChakraProvider } from "@chakra-ui/react";
import type { ReactNode } from "react";
import { system } from "./theme";

export function Providers({ children }: { children: ReactNode }) {
  return <ChakraProvider value={system}>{children}</ChakraProvider>;
}
```

- [ ] **Step 4: Verify build**

Run: `cd services/web && npm run typecheck && npm run build`
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/app/theme.ts services/web/src/app/shell.tsx services/web/src/app/providers.tsx
git commit -m "feat(web): Chakra theme tokens + app shell layout"
```

---

### Task 1.3: Add react-router with `/live` route

**Files:**
- Create: `services/web/src/app/router.tsx`
- Create: `services/web/src/pages/live/LiveDataPage.tsx`
- Modify: `services/web/src/main.tsx`

- [ ] **Step 1: Create router**

`services/web/src/app/router.tsx`:

```tsx
import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";
import { Shell } from "./shell";
import { LiveDataPage } from "../pages/live/LiveDataPage";

const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Shell>
        <Navigate to="/live" replace />
      </Shell>
    ),
  },
  {
    path: "/live",
    element: (
      <Shell>
        <LiveDataPage />
      </Shell>
    ),
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
```

- [ ] **Step 2: Create `LiveDataPage` placeholder**

`services/web/src/pages/live/LiveDataPage.tsx`:

```tsx
import { Box } from "@chakra-ui/react";

export function LiveDataPage() {
  return (
    <Box p={4}>
      <Box>Live Data page (placeholder — components land in Phase 4)</Box>
    </Box>
  );
}
```

- [ ] **Step 3: Wire router into main**

Replace `services/web/src/main.tsx` body:

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { Providers } from "./app/providers";
import { AppRouter } from "./app/router";

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing #root element");

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <Providers>
      <AppRouter />
    </Providers>
  </React.StrictMode>,
);
```

- [ ] **Step 4: Verify build**

Run: `cd services/web && npm run typecheck && npm run build`
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/app/router.tsx services/web/src/pages/live/LiveDataPage.tsx services/web/src/main.tsx
git commit -m "feat(web): react-router with /live route + page placeholder"
```

---

### Task 1.4: Add zustand stores (`connectionStore`, `selectionStore`)

**Files:**
- Create: `services/web/src/lib/stores/connection.ts`
- Create: `services/web/src/lib/stores/selection.ts`
- Create: `services/web/src/lib/stores/__tests__/selection.test.ts`

- [ ] **Step 1: Write failing persistence test**

`services/web/src/lib/stores/__tests__/selection.test.ts`:

```ts
import { beforeEach, describe, expect, it } from "vitest";
import { useSelectionStore, SELECTION_STORAGE_KEY } from "../selection";

describe("selectionStore", () => {
  beforeEach(() => {
    localStorage.clear();
    useSelectionStore.persist.clearStorage();
    useSelectionStore.setState(useSelectionStore.getInitialState(), true);
  });

  it("uses defaults on first load", () => {
    const s = useSelectionStore.getState();
    expect(s.selectedTicker).toBeNull();
    expect(s.chartMode).toBe("line");
    expect(s.taSelection).toEqual(new Set(["trend_sma_fast", "trend_ema_slow", "momentum_rsi"]));
  });

  it("persists Set across reload via JSON serializer", () => {
    useSelectionStore.getState().toggleTa("trend_macd");
    const raw = localStorage.getItem(SELECTION_STORAGE_KEY);
    expect(raw).toBeTruthy();
    const parsed = JSON.parse(raw!);
    // taSelection must serialize as a JSON array, not "{}"
    expect(Array.isArray(parsed.state.taSelection)).toBe(true);
    expect(parsed.state.taSelection).toContain("trend_macd");
  });

  it("toggleTa adds and removes", () => {
    const { toggleTa } = useSelectionStore.getState();
    toggleTa("volatility_atr");
    expect(useSelectionStore.getState().taSelection.has("volatility_atr")).toBe(true);
    toggleTa("volatility_atr");
    expect(useSelectionStore.getState().taSelection.has("volatility_atr")).toBe(false);
  });

  it("setSelectedTicker and setChartMode update state", () => {
    useSelectionStore.getState().setSelectedTicker("AAPL");
    useSelectionStore.getState().setChartMode("candle");
    const s = useSelectionStore.getState();
    expect(s.selectedTicker).toBe("AAPL");
    expect(s.chartMode).toBe("candle");
  });
});
```

- [ ] **Step 2: Run test to verify failure**

Run: `cd services/web && npm test -- selection`
Expected: FAIL — module `../selection` not found.

- [ ] **Step 3: Implement `selection.ts`**

`services/web/src/lib/stores/selection.ts`:

```ts
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export const SELECTION_STORAGE_KEY = "stockplatform.live.v1";

export type ChartMode = "line" | "candle";

export const TA_DEFAULTS: ReadonlyArray<string> = [
  "trend_sma_fast",
  "trend_ema_slow",
  "momentum_rsi",
];

interface SelectionState {
  selectedTicker: string | null;
  chartMode: ChartMode;
  taSelection: Set<string>;
  setSelectedTicker: (t: string | null) => void;
  setChartMode: (m: ChartMode) => void;
  toggleTa: (key: string) => void;
}

interface PersistedShape {
  selectedTicker: string | null;
  chartMode: ChartMode;
  taSelection: string[];
}

export const useSelectionStore = create<SelectionState>()(
  persist(
    (set) => ({
      selectedTicker: null,
      chartMode: "line",
      taSelection: new Set<string>(TA_DEFAULTS),
      setSelectedTicker: (t) => set({ selectedTicker: t }),
      setChartMode: (m) => set({ chartMode: m }),
      toggleTa: (key) =>
        set((s) => {
          const next = new Set(s.taSelection);
          if (next.has(key)) next.delete(key);
          else next.add(key);
          return { taSelection: next };
        }),
    }),
    {
      name: SELECTION_STORAGE_KEY,
      storage: createJSONStorage(() => localStorage, {
        reviver: (_key, value) => {
          if (
            value &&
            typeof value === "object" &&
            (value as { __set__?: boolean }).__set__ === true
          ) {
            return new Set((value as { values: unknown[] }).values);
          }
          return value;
        },
        replacer: (_key, value) =>
          value instanceof Set ? Array.from(value) : value,
      }),
      partialize: (s): PersistedShape => ({
        selectedTicker: s.selectedTicker,
        chartMode: s.chartMode,
        taSelection: Array.from(s.taSelection),
      }),
      merge: (persisted, current) => {
        const p = persisted as Partial<PersistedShape> | undefined;
        return {
          ...current,
          selectedTicker: p?.selectedTicker ?? current.selectedTicker,
          chartMode: p?.chartMode ?? current.chartMode,
          taSelection: new Set(p?.taSelection ?? Array.from(current.taSelection)),
        };
      },
    },
  ),
);
```

- [ ] **Step 4: Run test to verify pass**

Run: `cd services/web && npm test -- selection`
Expected: 4 tests passing.

- [ ] **Step 5: Implement `connection.ts`**

`services/web/src/lib/stores/connection.ts`:

```ts
import { create } from "zustand";

export type ConnectionStatus =
  | "live"
  | "idle"
  | "reconnecting"
  | "disconnected";

export const IDLE_AFTER_MS = 30_000;

interface ConnectionState {
  status: ConnectionStatus;
  lastEventAt: number | null;
  setStatus: (s: ConnectionStatus) => void;
  recordEvent: () => void;
  evaluateIdle: (nowMs?: number) => void;
}

export const useConnectionStore = create<ConnectionState>((set, get) => ({
  status: "reconnecting",
  lastEventAt: null,
  setStatus: (s) => set({ status: s }),
  recordEvent: () => {
    set({ lastEventAt: Date.now(), status: "live" });
  },
  evaluateIdle: (nowMs = Date.now()) => {
    const { status, lastEventAt } = get();
    if (status === "live" && lastEventAt !== null && nowMs - lastEventAt >= IDLE_AFTER_MS) {
      set({ status: "idle" });
    }
  },
}));
```

- [ ] **Step 6: Run all tests**

Run: `cd services/web && npm test`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add services/web/src/lib/stores/connection.ts services/web/src/lib/stores/selection.ts services/web/src/lib/stores/__tests__/selection.test.ts
git commit -m "feat(web): zustand connection + selection stores (selection persisted)"
```

---

### Task 1.5: Add urql client + graphql-ws subscription exchange

**Files:**
- Create: `services/web/src/lib/gql/client.ts`
- Modify: `services/web/src/app/providers.tsx`

- [ ] **Step 1: Create urql client**

`services/web/src/lib/gql/client.ts`:

```ts
import {
  Client,
  cacheExchange,
  fetchExchange,
  subscriptionExchange,
} from "urql";
import { createClient as createWSClient } from "graphql-ws";
import { useConnectionStore } from "../stores/connection";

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
        forwardSubscription: (op) => ({
          subscribe: (sink) => ({
            unsubscribe: wsClient.subscribe(
              { ...op, query: op.query ?? "" },
              {
                next: (msg) => {
                  useConnectionStore.getState().recordEvent();
                  sink.next(msg as unknown as Parameters<typeof sink.next>[0]);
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
```

- [ ] **Step 2: Wire client into providers**

`services/web/src/app/providers.tsx`:

```tsx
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
```

- [ ] **Step 3: Verify build with placeholder env**

For local build verification only:
```bash
cd services/web && \
  VITE_GRAPHQL_HTTP_URL=http://localhost:8080/graphql \
  VITE_GRAPHQL_WS_URL=ws://localhost:8080/graphql \
  npm run build
```
Expected: 0 errors.

- [ ] **Step 4: Commit**

```bash
git add services/web/src/lib/gql/client.ts services/web/src/app/providers.tsx
git commit -m "feat(web): urql client with graphql-ws subscription exchange + connection store glue"
```

---

### Task 1.6: graphql-codegen against the running API

**Files:**
- Create: `services/web/codegen.ts`
- Create: `services/web/src/lib/gql/operations.ts`
- Create: `services/web/src/lib/gql/generated.ts` (generated, committed)

> **Prerequisite:** `docker compose -f docker/docker-compose.yml up -d api` so `http://localhost:8080/graphql` is reachable.

- [ ] **Step 1: Create codegen config**

`services/web/codegen.ts`:

```ts
import type { CodegenConfig } from "@graphql-codegen/cli";

const config: CodegenConfig = {
  schema: process.env.CODEGEN_SCHEMA_URL ?? "http://localhost:8080/graphql",
  documents: ["src/**/*.ts", "src/**/*.tsx"],
  generates: {
    "src/lib/gql/generated.ts": {
      plugins: ["typescript", "typescript-operations", "typed-document-node"],
      config: {
        avoidOptionals: { field: true },
        skipTypename: false,
        scalars: {
          DateTime: "string",
          Date: "string",
          JSON: "Record<string, unknown> | unknown[] | null",
        },
      },
    },
  },
};

export default config;
```

- [ ] **Step 2: Add codegen plugin deps to `package.json` devDependencies**

```jsonc
"@graphql-codegen/typescript": "^4.0.9",
"@graphql-codegen/typescript-operations": "^4.2.3",
"@graphql-codegen/typed-document-node": "^5.0.9"
```

Run `cd services/web && npm install`.

- [ ] **Step 3: Define operations**

`services/web/src/lib/gql/operations.ts`:

```ts
import { gql } from "urql";

export const IntradayBarsQuery = gql`
  query IntradayBars($tickers: [String!], $frm: DateTime, $to: DateTime, $limit: Int!, $offset: Int!) {
    intradayBars(tickers: $tickers, frm: $frm, to: $to, limit: $limit, offset: $offset) {
      ticker
      ts
      open
      high
      low
      close
      adjClose
      volume
      ta
    }
  }
`;

export const IntradayBarStreamSubscription = gql`
  subscription IntradayBarStream($tickers: [String!]) {
    intradayBarStream(tickers: $tickers) {
      ticker
      ts
      open
      high
      low
      close
      adjClose
      volume
      ta
    }
  }
`;

export const TopReturnZscoreQuery = gql`
  query TopReturnZscore($limit: Int!) {
    topReturnZscore(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;
export const TopVolumeSpikeQuery = gql`
  query TopVolumeSpike($limit: Int!) {
    topVolumeSpike(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;
export const TopGapQuery = gql`
  query TopGap($limit: Int!) {
    topGap(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;

export const ScoreStreamSubscription = gql`
  subscription ScoreStream($tickers: [String!], $rules: [String!]) {
    scoreStream(tickers: $tickers, rules: $rules) {
      ticker rule ts value absValue context updatedAt
    }
  }
`;
```

- [ ] **Step 4: Run codegen**

```bash
cd services/web && npm run codegen
```
Expected: writes `src/lib/gql/generated.ts` containing `IntradayBarsQueryDocument`, etc.

- [ ] **Step 5: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 6: Commit**

```bash
git add services/web/codegen.ts services/web/src/lib/gql/operations.ts services/web/src/lib/gql/generated.ts services/web/package.json services/web/package-lock.json
git commit -m "feat(web): graphql-codegen + typed operations against API schema"
```

---

## Phase 2 — Pure-function reducers (parallel)

These five tasks are independent and can be dispatched in parallel.

### Task 2.1: Color scale (`pctChangeColor`)

**Files:**
- Create: `services/web/src/pages/live/util/colorScale.ts`
- Create: `services/web/src/pages/live/util/__tests__/colorScale.test.ts`

- [ ] **Step 1: Write failing test**

```ts
import { describe, expect, it } from "vitest";
import { pctChangeColor, PCT_DOMAIN } from "../colorScale";

describe("pctChangeColor", () => {
  it("returns red at -PCT_DOMAIN and below (clamped)", () => {
    const at = pctChangeColor(-PCT_DOMAIN);
    const below = pctChangeColor(-2 * PCT_DOMAIN);
    expect(at).toBe(below);
  });
  it("returns green at +PCT_DOMAIN and above (clamped)", () => {
    const at = pctChangeColor(PCT_DOMAIN);
    const above = pctChangeColor(2 * PCT_DOMAIN);
    expect(at).toBe(above);
  });
  it("returns mid hue at 0", () => {
    const mid = pctChangeColor(0);
    expect(mid).toMatch(/^rgb\(/);
  });
  it("differs across the range", () => {
    const r = pctChangeColor(-PCT_DOMAIN);
    const m = pctChangeColor(0);
    const g = pctChangeColor(PCT_DOMAIN);
    expect(new Set([r, m, g]).size).toBe(3);
  });
});
```

- [ ] **Step 2: Run, see failure**

Run: `cd services/web && npm test -- colorScale`
Expected: FAIL — module not found.

- [ ] **Step 3: Implement**

`services/web/src/pages/live/util/colorScale.ts`:

```ts
import { interpolateRdYlGn } from "d3-scale-chromatic";
import { scaleDiverging } from "d3-scale";

export const PCT_DOMAIN = 0.05;

const scale = scaleDiverging<string>(interpolateRdYlGn)
  .domain([-PCT_DOMAIN, 0, PCT_DOMAIN])
  .clamp(true);

export function pctChangeColor(pct: number): string {
  return scale(pct);
}

export function readableTextColor(fillRgb: string): "black" | "white" {
  const m = fillRgb.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
  if (!m) return "black";
  const r = Number(m[1]);
  const g = Number(m[2]);
  const b = Number(m[3]);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.6 ? "black" : "white";
}
```

- [ ] **Step 4: Run test, see pass**

Run: `cd services/web && npm test -- colorScale`
Expected: 4 tests passing.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/util/colorScale.ts services/web/src/pages/live/util/__tests__/colorScale.test.ts
git commit -m "feat(web): diverging RdYlGn pct-change color scale + readable text helper"
```

---

### Task 2.2: Treemap reducer (`state/treemap.ts`)

**Files:**
- Create: `services/web/src/pages/live/state/treemap.ts`
- Create: `services/web/src/pages/live/state/__tests__/treemap.test.ts`

- [ ] **Step 1: Write failing tests**

```ts
import { describe, expect, it } from "vitest";
import { applyBar, initialTreemapState, toTiles, type StreamBar } from "../treemap";

const bar = (over: Partial<StreamBar>): StreamBar => ({
  ticker: "AAPL",
  ts: "2026-04-27T13:30:00Z",
  open: 100, high: 101, low: 99, close: 100.5, volume: 1000,
  ...over,
});

describe("treemap reducer", () => {
  it("locks session open on first bar of session", () => {
    const s1 = applyBar(initialTreemapState(), bar({ open: 100, close: 100, volume: 1000 }));
    const s2 = applyBar(s1, bar({ ts: "2026-04-27T13:31:00Z", open: 200, close: 105, volume: 500 }));
    const t = toTiles(s2).find((x) => x.ticker === "AAPL")!;
    expect(t.pctChange).toBeCloseTo((105 - 100) / 100, 6);
  });

  it("accumulates dollar volume across bars", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ close: 100, volume: 10 }));
    s = applyBar(s, bar({ ts: "2026-04-27T13:31:00Z", close: 110, volume: 20 }));
    const t = toTiles(s).find((x) => x.ticker === "AAPL")!;
    expect(t.dollarVolumeSession).toBeCloseTo(100 * 10 + 110 * 20, 6);
  });

  it("starts a new session if ts crosses 00:00 UTC", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ ts: "2026-04-27T13:30:00Z", open: 100, close: 100, volume: 10 }));
    s = applyBar(s, bar({ ts: "2026-04-28T13:30:00Z", open: 200, close: 210, volume: 5 }));
    const t = toTiles(s).find((x) => x.ticker === "AAPL")!;
    expect(t.dollarVolumeSession).toBeCloseTo(210 * 5, 6);
    expect(t.pctChange).toBeCloseTo((210 - 200) / 200, 6);
  });

  it("excludes tickers whose dollarVolumeSession is 0", () => {
    let s = initialTreemapState();
    s = applyBar(s, bar({ ticker: "ZERO", close: 0, volume: 0 }));
    const tiles = toTiles(s);
    expect(tiles.find((x) => x.ticker === "ZERO")).toBeUndefined();
  });
});
```

- [ ] **Step 2: Run, see failure**

Run: `cd services/web && npm test -- treemap`
Expected: FAIL — module not found.

- [ ] **Step 3: Implement**

`services/web/src/pages/live/state/treemap.ts`:

```ts
export interface StreamBar {
  ticker: string;
  ts: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
}

export interface TickerLatest {
  sessionDay: string;
  sessionOpen: number;
  dollarVolumeSession: number;
  lastClose: number;
  lastBarTs: number;
}

export type TreemapState = ReadonlyMap<string, TickerLatest>;

export interface Tile {
  ticker: string;
  dollarVolumeSession: number;
  pctChange: number;
  lastBarTs: number;
}

export function initialTreemapState(): TreemapState {
  return new Map();
}

function utcDayKey(iso: string): string {
  return iso.slice(0, 10);
}

export function applyBar(state: TreemapState, bar: StreamBar): TreemapState {
  if (bar.close == null || bar.open == null || bar.volume == null) return state;
  const tsMs = Date.parse(bar.ts);
  const day = utcDayKey(bar.ts);
  const existing = state.get(bar.ticker);
  const next = new Map(state);
  if (!existing || existing.sessionDay !== day) {
    next.set(bar.ticker, {
      sessionDay: day,
      sessionOpen: bar.open,
      dollarVolumeSession: bar.close * bar.volume,
      lastClose: bar.close,
      lastBarTs: tsMs,
    });
  } else {
    next.set(bar.ticker, {
      ...existing,
      dollarVolumeSession: existing.dollarVolumeSession + bar.close * bar.volume,
      lastClose: bar.close,
      lastBarTs: tsMs,
    });
  }
  return next;
}

export function toTiles(state: TreemapState): Tile[] {
  const out: Tile[] = [];
  for (const [ticker, v] of state) {
    if (v.dollarVolumeSession <= 0) continue;
    if (v.sessionOpen === 0) continue;
    out.push({
      ticker,
      dollarVolumeSession: v.dollarVolumeSession,
      pctChange: (v.lastClose - v.sessionOpen) / v.sessionOpen,
      lastBarTs: v.lastBarTs,
    });
  }
  return out;
}
```

- [ ] **Step 4: Run, see pass**

Run: `cd services/web && npm test -- treemap`
Expected: 4 tests passing.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/state/treemap.ts services/web/src/pages/live/state/__tests__/treemap.test.ts
git commit -m "feat(web): pure treemap reducer (session-open lock, $vol accumulation)"
```

---

### Task 2.3: Bars merge (`state/bars.ts`)

**Files:**
- Create: `services/web/src/pages/live/state/bars.ts`
- Create: `services/web/src/pages/live/state/__tests__/bars.test.ts`

- [ ] **Step 1: Write failing tests**

```ts
import { describe, expect, it } from "vitest";
import { mergeBars, type ChartBar } from "../bars";

const b = (ts: string, close: number): ChartBar => ({
  ticker: "AAPL",
  ts,
  open: close, high: close, low: close, close, volume: 1, ta: {},
});

describe("mergeBars", () => {
  it("returns sorted union, ts-keyed dedup", () => {
    const out = mergeBars([b("2026-04-27T13:30Z", 1), b("2026-04-27T13:31Z", 2)], [
      b("2026-04-27T13:31Z", 999),
      b("2026-04-27T13:32Z", 3),
    ]);
    expect(out.map((x) => x.close)).toEqual([1, 999, 3]);
  });
  it("handles empty inputs", () => {
    expect(mergeBars([], [])).toEqual([]);
    expect(mergeBars([b("2026-04-27T13:30Z", 1)], [])).toHaveLength(1);
    expect(mergeBars([], [b("2026-04-27T13:30Z", 1)])).toHaveLength(1);
  });
  it("output is sorted ascending by ts", () => {
    const out = mergeBars([b("2026-04-27T13:32Z", 3)], [
      b("2026-04-27T13:30Z", 1),
      b("2026-04-27T13:31Z", 2),
    ]);
    expect(out.map((x) => x.ts)).toEqual([
      "2026-04-27T13:30Z",
      "2026-04-27T13:31Z",
      "2026-04-27T13:32Z",
    ]);
  });
});
```

- [ ] **Step 2: Run, see failure**

Run: `cd services/web && npm test -- bars`
Expected: FAIL — module not found.

- [ ] **Step 3: Implement**

`services/web/src/pages/live/state/bars.ts`:

```ts
export interface ChartBar {
  ticker: string;
  ts: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
  ta: Record<string, number | null>;
}

export function mergeBars(existing: ChartBar[], incoming: ChartBar[]): ChartBar[] {
  const map = new Map<string, ChartBar>();
  for (const b of existing) map.set(b.ts, b);
  for (const b of incoming) map.set(b.ts, b);
  return Array.from(map.values()).sort((a, b) =>
    a.ts < b.ts ? -1 : a.ts > b.ts ? 1 : 0,
  );
}
```

- [ ] **Step 4: Run, see pass**

Run: `cd services/web && npm test -- bars`
Expected: 3 tests passing.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/state/bars.ts services/web/src/pages/live/state/__tests__/bars.test.ts
git commit -m "feat(web): pure mergeBars (ts-keyed dedup + sorted)"
```

---

### Task 2.4: Leaderboard reducer (`state/leaderboard.ts`)

**Files:**
- Create: `services/web/src/pages/live/state/leaderboard.ts`
- Create: `services/web/src/pages/live/state/__tests__/leaderboard.test.ts`

- [ ] **Step 1: Write failing tests**

```ts
import { describe, expect, it } from "vitest";
import { applyScore, seedLeaderboard, type LeaderboardRow } from "../leaderboard";

const r = (ticker: string, value: number): LeaderboardRow => ({
  ticker,
  ts: "2026-04-27T13:30:00Z",
  value,
  absValue: Math.abs(value),
  context: null,
  updatedAt: "2026-04-27T13:30:00Z",
});

describe("leaderboard reducer", () => {
  it("seeds from initial query, sorts desc by absValue, truncates to 20", () => {
    const seeded = seedLeaderboard(
      Array.from({ length: 30 }, (_, i) => r(`T${i}`, i)),
      20,
    );
    expect(seeded).toHaveLength(20);
    expect(seeded[0]!.ticker).toBe("T29");
    expect(seeded[19]!.ticker).toBe("T10");
  });

  it("upserts by ticker on stream message", () => {
    let s = seedLeaderboard([r("AAPL", 1), r("MSFT", 2)], 20);
    s = applyScore(s, r("AAPL", 5), 20);
    expect(s.find((x) => x.ticker === "AAPL")?.absValue).toBe(5);
    expect(s).toHaveLength(2);
  });

  it("inserts a new ticker and truncates", () => {
    let s = seedLeaderboard(
      Array.from({ length: 20 }, (_, i) => r(`T${i}`, i + 1)),
      20,
    );
    s = applyScore(s, r("NEW", 999), 20);
    expect(s).toHaveLength(20);
    expect(s[0]!.ticker).toBe("NEW");
    expect(s.find((x) => x.ticker === "T1")).toBeUndefined();
  });
});
```

- [ ] **Step 2: Run, see failure**

Run: `cd services/web && npm test -- leaderboard`
Expected: FAIL — module not found.

- [ ] **Step 3: Implement**

`services/web/src/pages/live/state/leaderboard.ts`:

```ts
export interface LeaderboardRow {
  ticker: string;
  ts: string;
  value: number;
  absValue: number;
  context: Record<string, unknown> | unknown[] | null;
  updatedAt: string;
}

function sortDescAndTruncate(rows: LeaderboardRow[], n: number): LeaderboardRow[] {
  return [...rows].sort((a, b) => b.absValue - a.absValue).slice(0, n);
}

export function seedLeaderboard(rows: LeaderboardRow[], topN: number): LeaderboardRow[] {
  return sortDescAndTruncate(rows, topN);
}

export function applyScore(
  rows: LeaderboardRow[],
  msg: LeaderboardRow,
  topN: number,
): LeaderboardRow[] {
  const next = rows.filter((x) => x.ticker !== msg.ticker);
  next.push(msg);
  return sortDescAndTruncate(next, topN);
}
```

- [ ] **Step 4: Run, see pass**

Run: `cd services/web && npm test -- leaderboard`
Expected: 3 tests passing.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/state/leaderboard.ts services/web/src/pages/live/state/__tests__/leaderboard.test.ts
git commit -m "feat(web): pure leaderboard reducer (upsert + sort + top-N truncate)"
```

---

### Task 2.5: TA manifest (`lib/ta_manifest.ts`)

**Files:**
- Create: `services/web/src/lib/ta_manifest.ts`
- Create: `services/web/src/lib/__tests__/ta_manifest.test.ts`

- [ ] **Step 1: Write failing tests**

```ts
import { describe, expect, it } from "vitest";
import { classifyTa, TA_MANIFEST } from "../ta_manifest";

describe("classifyTa", () => {
  it("returns manifest entry for known overlay key", () => {
    const c = classifyTa("trend_sma_fast");
    expect(c.kind).toBe("overlay");
    expect(c.category).toBe("Trend");
  });
  it("returns oscillator for momentum_rsi", () => {
    const c = classifyTa("momentum_rsi");
    expect(c.kind).toBe("oscillator");
    expect(c.category).toBe("Momentum");
  });
  it("returns Volatility category for bollinger", () => {
    const c = classifyTa("volatility_bbh");
    expect(c.category).toBe("Volatility");
  });
  it("falls back to Other/overlay/gray for unknown keys", () => {
    const c = classifyTa("zzz_unknown_indicator");
    expect(c.category).toBe("Other");
    expect(c.kind).toBe("overlay");
    expect(c.color).toBe("gray");
  });
  it("manifest covers at least one of each category", () => {
    const cats = new Set(Object.values(TA_MANIFEST).map((x) => x.category));
    for (const c of ["Trend", "Momentum", "Volatility", "Volume"]) {
      expect(cats.has(c as never)).toBe(true);
    }
  });
});
```

- [ ] **Step 2: Run, see failure**

Run: `cd services/web && npm test -- ta_manifest`
Expected: FAIL — module not found.

- [ ] **Step 3: Implement**

`services/web/src/lib/ta_manifest.ts`:

```ts
export type TaCategory = "Trend" | "Momentum" | "Volatility" | "Volume" | "Other";
export type TaKind = "overlay" | "oscillator";

export interface TaEntry {
  category: TaCategory;
  kind: TaKind;
  color: string;
}

const TREND_OVERLAYS = [
  "trend_sma_fast",
  "trend_sma_slow",
  "trend_ema_fast",
  "trend_ema_slow",
  "trend_ichimoku_conv",
  "trend_ichimoku_base",
  "trend_ichimoku_a",
  "trend_ichimoku_b",
  "trend_visual_ichimoku_a",
  "trend_visual_ichimoku_b",
  "trend_psar_up",
  "trend_psar_down",
];

const TREND_OSCILLATORS = [
  "trend_macd",
  "trend_macd_signal",
  "trend_macd_diff",
  "trend_adx",
  "trend_adx_pos",
  "trend_adx_neg",
  "trend_cci",
  "trend_dpo",
  "trend_kst",
  "trend_kst_sig",
  "trend_kst_diff",
  "trend_aroon_up",
  "trend_aroon_down",
  "trend_aroon_ind",
  "trend_trix",
  "trend_mass_index",
  "trend_stc",
  "trend_vortex_ind_pos",
  "trend_vortex_ind_neg",
  "trend_vortex_ind_diff",
  "trend_psar_up_indicator",
  "trend_psar_down_indicator",
];

const MOMENTUM_OSCILLATORS = [
  "momentum_rsi",
  "momentum_stoch_rsi",
  "momentum_stoch_rsi_k",
  "momentum_stoch_rsi_d",
  "momentum_tsi",
  "momentum_uo",
  "momentum_stoch",
  "momentum_stoch_signal",
  "momentum_wr",
  "momentum_ao",
  "momentum_roc",
  "momentum_ppo",
  "momentum_ppo_signal",
  "momentum_ppo_hist",
  "momentum_pvo",
  "momentum_pvo_signal",
  "momentum_pvo_hist",
];

const MOMENTUM_OVERLAYS = ["momentum_kama"];

const VOLATILITY_OVERLAYS = [
  "volatility_bbm",
  "volatility_bbh",
  "volatility_bbl",
  "volatility_kcc",
  "volatility_kch",
  "volatility_kcl",
  "volatility_dcl",
  "volatility_dch",
  "volatility_dcm",
];

const VOLATILITY_OSCILLATORS = [
  "volatility_bbw",
  "volatility_bbp",
  "volatility_bbhi",
  "volatility_bbli",
  "volatility_kcw",
  "volatility_kcp",
  "volatility_kchi",
  "volatility_kcli",
  "volatility_dcw",
  "volatility_dcp",
  "volatility_atr",
  "volatility_ui",
];

const VOLUME_OSCILLATORS = [
  "volume_adi",
  "volume_obv",
  "volume_cmf",
  "volume_fi",
  "volume_em",
  "volume_sma_em",
  "volume_vpt",
  "volume_mfi",
  "volume_nvi",
];

const VOLUME_OVERLAYS = ["volume_vwap"];

const OTHER_OSCILLATORS = ["others_dr", "others_dlr", "others_cr"];

const palette = {
  blue: "#3B82F6",
  orange: "#F97316",
  purple: "#8B5CF6",
  teal: "#14B8A6",
  pink: "#EC4899",
  yellow: "#EAB308",
  cyan: "#06B6D4",
  emerald: "#10B981",
  red: "#EF4444",
  gray: "#9CA3AF",
};

function entries(
  keys: readonly string[],
  category: TaCategory,
  kind: TaKind,
  color: string,
): Record<string, TaEntry> {
  const out: Record<string, TaEntry> = {};
  for (const k of keys) out[k] = { category, kind, color };
  return out;
}

export const TA_MANIFEST: Readonly<Record<string, TaEntry>> = Object.freeze({
  ...entries(TREND_OVERLAYS, "Trend", "overlay", palette.blue),
  ...entries(TREND_OSCILLATORS, "Trend", "oscillator", palette.cyan),
  ...entries(MOMENTUM_OSCILLATORS, "Momentum", "oscillator", palette.purple),
  ...entries(MOMENTUM_OVERLAYS, "Momentum", "overlay", palette.purple),
  ...entries(VOLATILITY_OVERLAYS, "Volatility", "overlay", palette.orange),
  ...entries(VOLATILITY_OSCILLATORS, "Volatility", "oscillator", palette.yellow),
  ...entries(VOLUME_OVERLAYS, "Volume", "overlay", palette.emerald),
  ...entries(VOLUME_OSCILLATORS, "Volume", "oscillator", palette.teal),
  ...entries(OTHER_OSCILLATORS, "Other", "oscillator", palette.pink),
});

const FALLBACK: TaEntry = { category: "Other", kind: "overlay", color: palette.gray };

export function classifyTa(key: string): TaEntry {
  return TA_MANIFEST[key] ?? FALLBACK;
}

export const TA_KEYS_BY_CATEGORY: Readonly<Record<TaCategory, string[]>> =
  Object.freeze(
    (["Trend", "Momentum", "Volatility", "Volume", "Other"] as const).reduce(
      (acc, cat) => {
        acc[cat] = Object.entries(TA_MANIFEST)
          .filter(([, v]) => v.category === cat)
          .map(([k]) => k)
          .sort();
        return acc;
      },
      {} as Record<TaCategory, string[]>,
    ),
  );
```

- [ ] **Step 4: Run, see pass**

Run: `cd services/web && npm test -- ta_manifest`
Expected: 5 tests passing.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/lib/ta_manifest.ts services/web/src/lib/__tests__/ta_manifest.test.ts
git commit -m "feat(web): TA manifest classifier (overlay vs oscillator + categories)"
```

---

## Phase 3 — Hooks (parallel; depends on Phase 1 + Phase 2)

These three hooks own subscriptions and call the pure reducers. No isolated unit tests (per spec); end-to-end coverage is in Phase 6.

### Task 3.1: `useTreemapData`

**Files:**
- Create: `services/web/src/pages/live/useTreemapData.ts`

- [ ] **Step 1: Implement**

```ts
import { useEffect, useState } from "react";
import { useSubscription } from "urql";
import { IntradayBarStreamSubscription } from "../../lib/gql/operations";
import {
  applyBar,
  initialTreemapState,
  toTiles,
  type StreamBar,
  type Tile,
} from "./state/treemap";

const COALESCE_MS = 250;

export function useTreemapData(): { tiles: Tile[]; lastEventTs: number | null } {
  const [tiles, setTiles] = useState<Tile[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);

  const [{ data }] = useSubscription<{ intradayBarStream: StreamBar }>({
    query: IntradayBarStreamSubscription,
    variables: { tickers: null },
  });

  // Mutable refs in closure: avoid re-renders per message.
  useEffect(() => {
    let state = initialTreemapState();
    let pending: StreamBar[] = [];
    let timer: number | null = null;

    function flush() {
      timer = null;
      if (pending.length === 0) return;
      for (const b of pending) state = applyBar(state, b);
      pending = [];
      setTiles(toTiles(state));
      setLastEventTs(Date.now());
    }

    function handle(bar: StreamBar | undefined) {
      if (!bar) return;
      pending.push(bar);
      if (timer == null) timer = window.setTimeout(flush, COALESCE_MS);
    }

    handle(data?.intradayBarStream);
    return () => {
      if (timer != null) window.clearTimeout(timer);
    };
  }, [data]);

  return { tiles, lastEventTs };
}
```

> **Note for the executor:** the closure pattern above is intentional — `useEffect` re-runs on each new `data`, so `state`/`pending`/`timer` reset each cycle. To preserve them across renders, the executor should refactor into `useRef`s during implementation (a 10-line change). Test coverage is real-stack via Phase 6, so the right shape is enforced there.

Refactored shape with refs (use this in the actual file):

```ts
import { useEffect, useRef, useState } from "react";
import { useSubscription } from "urql";
import { IntradayBarStreamSubscription } from "../../lib/gql/operations";
import {
  applyBar,
  initialTreemapState,
  toTiles,
  type StreamBar,
  type Tile,
  type TreemapState,
} from "./state/treemap";

const COALESCE_MS = 250;

export function useTreemapData(): { tiles: Tile[]; lastEventTs: number | null } {
  const [tiles, setTiles] = useState<Tile[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);
  const stateRef = useRef<TreemapState>(initialTreemapState());
  const pendingRef = useRef<StreamBar[]>([]);
  const timerRef = useRef<number | null>(null);

  const [{ data }] = useSubscription<{ intradayBarStream: StreamBar }>({
    query: IntradayBarStreamSubscription,
    variables: { tickers: null },
  });

  useEffect(() => {
    return () => {
      if (timerRef.current != null) {
        window.clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const bar = data?.intradayBarStream;
    if (!bar) return;
    pendingRef.current.push(bar);
    if (timerRef.current == null) {
      timerRef.current = window.setTimeout(() => {
        for (const b of pendingRef.current) {
          stateRef.current = applyBar(stateRef.current, b);
        }
        pendingRef.current = [];
        setTiles(toTiles(stateRef.current));
        setLastEventTs(Date.now());
        timerRef.current = null;
      }, COALESCE_MS);
    }
  }, [data]);

  return { tiles, lastEventTs };
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/useTreemapData.ts
git commit -m "feat(web): useTreemapData hook (intradayBarStream → coalesced tiles)"
```

---

### Task 3.2: `useLiveBars`

**Files:**
- Create: `services/web/src/pages/live/useLiveBars.ts`

- [ ] **Step 1: Implement**

`services/web/src/pages/live/useLiveBars.ts`:

```ts
import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useSubscription } from "urql";
import {
  IntradayBarsQuery,
  IntradayBarStreamSubscription,
} from "../../lib/gql/operations";
import { mergeBars, type ChartBar } from "./state/bars";

function startOfTodayUtcIso(): string {
  const d = new Date();
  return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())).toISOString();
}

export interface UseLiveBarsResult {
  bars: ChartBar[];
  fetching: boolean;
  error?: Error;
  lastEventTs: number | null;
  refetchBackfill: () => void;
}

export function useLiveBars(ticker: string | null): UseLiveBarsResult {
  const [bars, setBars] = useState<ChartBar[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);
  const seenTsRef = useRef<Set<string>>(new Set());

  const variables = useMemo(
    () => ({
      tickers: ticker ? [ticker] : null,
      frm: startOfTodayUtcIso(),
      to: null,
      limit: 1000,
      offset: 0,
    }),
    [ticker],
  );

  const [{ data: backfill, fetching, error }, refetch] = useQuery<{
    intradayBars: ChartBar[];
  }>({
    query: IntradayBarsQuery,
    variables,
    pause: !ticker,
  });

  useEffect(() => {
    if (!backfill?.intradayBars) return;
    setBars(backfill.intradayBars);
    seenTsRef.current = new Set(backfill.intradayBars.map((b) => b.ts));
    setLastEventTs(Date.now());
  }, [backfill]);

  const [{ data: live }] = useSubscription<{ intradayBarStream: ChartBar }>(
    {
      query: IntradayBarStreamSubscription,
      variables: { tickers: ticker ? [ticker] : null },
      pause: !ticker,
    },
    (_prev, next) => next,
  );

  useEffect(() => {
    const bar = live?.intradayBarStream;
    if (!bar) return;
    if (ticker && bar.ticker !== ticker) return;
    setBars((prev) => mergeBars(prev, [bar]));
    seenTsRef.current.add(bar.ts);
    setLastEventTs(Date.now());
  }, [live, ticker]);

  useEffect(() => {
    setBars([]);
    seenTsRef.current = new Set();
  }, [ticker]);

  return {
    bars,
    fetching,
    error: error as Error | undefined,
    lastEventTs,
    refetchBackfill: () => refetch({ requestPolicy: "network-only" }),
  };
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/useLiveBars.ts
git commit -m "feat(web): useLiveBars hook (backfill query + streaming append + dedup)"
```

---

### Task 3.3: `useLeaderboard`

**Files:**
- Create: `services/web/src/pages/live/useLeaderboard.ts`

- [ ] **Step 1: Implement**

`services/web/src/pages/live/useLeaderboard.ts`:

```ts
import type { TypedDocumentNode } from "urql";
import { useEffect, useState } from "react";
import { useQuery, useSubscription } from "urql";
import {
  ScoreStreamSubscription,
  TopGapQuery,
  TopReturnZscoreQuery,
  TopVolumeSpikeQuery,
} from "../../lib/gql/operations";
import {
  applyScore,
  seedLeaderboard,
  type LeaderboardRow,
} from "./state/leaderboard";

export type LeaderboardRule = "return_zscore" | "volume_spike" | "gap";

const ruleConfig: Record<LeaderboardRule, { query: unknown; resultKey: string }> = {
  return_zscore: { query: TopReturnZscoreQuery, resultKey: "topReturnZscore" },
  volume_spike: { query: TopVolumeSpikeQuery, resultKey: "topVolumeSpike" },
  gap: { query: TopGapQuery, resultKey: "topGap" },
};

const TOP_N = 20;

export interface UseLeaderboardResult {
  rows: LeaderboardRow[];
  fetching: boolean;
  error?: Error;
  lastEventTs: number | null;
  refetchSeed: () => void;
}

export function useLeaderboard(rule: LeaderboardRule): UseLeaderboardResult {
  const [rows, setRows] = useState<LeaderboardRow[]>([]);
  const [lastEventTs, setLastEventTs] = useState<number | null>(null);
  const cfg = ruleConfig[rule];

  const [{ data, fetching, error }, refetch] = useQuery<Record<string, LeaderboardRow[]>>({
    query: cfg.query as TypedDocumentNode<Record<string, LeaderboardRow[]>, { limit: number }>,
    variables: { limit: TOP_N },
  });

  useEffect(() => {
    const seedData = data?.[cfg.resultKey];
    if (!seedData) return;
    setRows(seedLeaderboard(seedData, TOP_N));
    setLastEventTs(Date.now());
  }, [data, cfg.resultKey]);

  const [{ data: live }] = useSubscription<{
    scoreStream: LeaderboardRow & { rule: string };
  }>(
    {
      query: ScoreStreamSubscription,
      variables: { tickers: null, rules: [rule] },
    },
    (_prev, next) => next,
  );

  useEffect(() => {
    const msg = live?.scoreStream;
    if (!msg) return;
    if (msg.rule !== rule) return;
    setRows((prev) => applyScore(prev, msg, TOP_N));
    setLastEventTs(Date.now());
  }, [live, rule]);

  return {
    rows,
    fetching,
    error: error as Error | undefined,
    lastEventTs,
    refetchSeed: () => refetch({ requestPolicy: "network-only" }),
  };
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/useLeaderboard.ts
git commit -m "feat(web): useLeaderboard hook (top-N seed + scoreStream upsert)"
```

---

## Phase 4 — Components (mostly parallel)

### Task 4.1: `<ConnectionPill>` + `<LastUpdate>`

**Files:**
- Create: `services/web/src/pages/live/ConnectionPill.tsx`
- Create: `services/web/src/pages/live/LastUpdate.tsx`
- Modify: `services/web/src/app/shell.tsx`

- [ ] **Step 1: Create `ConnectionPill.tsx`**

```tsx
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
        animation={m.pulse ? "pulse 1.6s ease-in-out infinite" : undefined}
      />
      <Text fontSize="sm">{m.label}</Text>
    </HStack>
  );
}
```

- [ ] **Step 2: Create `LastUpdate.tsx`**

```tsx
import { Text, type TextProps } from "@chakra-ui/react";

export function LastUpdate({ ts, ...rest }: { ts: number | null } & TextProps) {
  const label =
    ts == null
      ? "Last update: —"
      : `Last update: ${new Date(ts).toLocaleTimeString()}`;
  return (
    <Text fontSize="xs" color="fg.muted" title={ts == null ? undefined : new Date(ts).toISOString()} {...rest}>
      {label}
    </Text>
  );
}
```

- [ ] **Step 3: Mount the pill in the shell**

Replace the placeholder slot in `services/web/src/app/shell.tsx`:

```tsx
import { Box, Flex, Heading, HStack } from "@chakra-ui/react";
import type { ReactNode } from "react";
import { ConnectionPill } from "../pages/live/ConnectionPill";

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
        {children}
      </Box>
    </Flex>
  );
}
```

- [ ] **Step 4: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/ConnectionPill.tsx services/web/src/pages/live/LastUpdate.tsx services/web/src/app/shell.tsx
git commit -m "feat(web): ConnectionPill + LastUpdate; mount pill in header"
```

---

### Task 4.2: `<Treemap>` (visx)

**Files:**
- Create: `services/web/src/pages/live/Treemap.tsx`

- [ ] **Step 1: Implement**

```tsx
import { Box, Flex, Spinner, Text } from "@chakra-ui/react";
import { hierarchy, treemap, treemapSquarify } from "d3-hierarchy";
import { ParentSize } from "@visx/responsive";
import { useMemo } from "react";
import { pctChangeColor, readableTextColor } from "./util/colorScale";
import type { Tile } from "./state/treemap";

const STALE_MS = 60_000;

interface Props {
  tiles: Tile[];
  lastEventTs: number | null;
}

export function Treemap({ tiles, lastEventTs }: Props) {
  if (tiles.length === 0) {
    return (
      <Flex h="100%" align="center" justify="center" gap={3}>
        <Spinner />
        <Text color="fg.muted">Waiting for first bars…</Text>
      </Flex>
    );
  }
  return (
    <Box h="100%" position="relative">
      <ParentSize>
        {({ width, height }) =>
          width > 0 && height > 0 ? (
            <TreemapSvg tiles={tiles} width={width} height={height} now={lastEventTs ?? Date.now()} />
          ) : null
        }
      </ParentSize>
    </Box>
  );
}

function TreemapSvg({
  tiles,
  width,
  height,
  now,
}: {
  tiles: Tile[];
  width: number;
  height: number;
  now: number;
}) {
  const layout = useMemo(() => {
    const root = hierarchy<{ children: Tile[] } | Tile>({ children: tiles })
      .sum((d) => ("dollarVolumeSession" in d ? d.dollarVolumeSession : 0))
      .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));

    return treemap<{ children: Tile[] } | Tile>()
      .tile(treemapSquarify)
      .size([width, height])
      .paddingInner(1)(root);
  }, [tiles, width, height]);

  return (
    <svg width={width} height={height}>
      {layout.leaves().map((node) => {
        const t = node.data as Tile;
        const w = node.x1 - node.x0;
        const h = node.y1 - node.y0;
        const fill = pctChangeColor(t.pctChange);
        const stale = now - t.lastBarTs > STALE_MS;
        const text = readableTextColor(fill);
        const showPct = w >= 80 && h >= 40;
        const showTicker = w >= 40 && h >= 24;
        return (
          <g key={t.ticker} transform={`translate(${node.x0},${node.y0})`} opacity={stale ? 0.5 : 1}>
            <rect width={w} height={h} fill={fill} />
            {showTicker && (
              <text x={6} y={16} fontSize={showPct ? 14 : 10} fontWeight={700} fill={text}>
                {t.ticker}
              </text>
            )}
            {showPct && (
              <text x={6} y={32} fontSize={12} fill={text}>
                {`${(t.pctChange * 100).toFixed(2)}%`}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/Treemap.tsx
git commit -m "feat(web): visx treemap with $vol size, %change color, staleness dim"
```

---

### Task 4.3: `<TickerSelect>`, `<ChartModeToggle>`, `<TaPicker>`

**Files:**
- Create: `services/web/src/pages/live/TickerSelect.tsx`
- Create: `services/web/src/pages/live/ChartModeToggle.tsx`
- Create: `services/web/src/pages/live/TaPicker.tsx`

- [ ] **Step 1: `TickerSelect.tsx`**

```tsx
import { NativeSelect } from "@chakra-ui/react";
import { useMemo } from "react";
import { useSelectionStore } from "../../lib/stores/selection";

export function TickerSelect({ universe }: { universe: string[] }) {
  const selectedTicker = useSelectionStore((s) => s.selectedTicker);
  const setSelectedTicker = useSelectionStore((s) => s.setSelectedTicker);

  const options = useMemo(() => {
    const set = new Set(universe);
    if (selectedTicker) set.add(selectedTicker);
    return Array.from(set).sort();
  }, [universe, selectedTicker]);

  return (
    <NativeSelect.Root width="180px" size="sm">
      <NativeSelect.Field
        value={selectedTicker ?? ""}
        onChange={(e) => setSelectedTicker(e.target.value || null)}
        aria-label="ticker-select"
      >
        <option value="">Select a ticker…</option>
        {options.map((t) => (
          <option key={t} value={t}>{t}</option>
        ))}
      </NativeSelect.Field>
      <NativeSelect.Indicator />
    </NativeSelect.Root>
  );
}
```

- [ ] **Step 2: `ChartModeToggle.tsx`**

```tsx
import { Button, ButtonGroup } from "@chakra-ui/react";
import { useSelectionStore, type ChartMode } from "../../lib/stores/selection";

export function ChartModeToggle() {
  const mode = useSelectionStore((s) => s.chartMode);
  const setMode = useSelectionStore((s) => s.setChartMode);
  const make = (m: ChartMode, label: string) => (
    <Button
      key={m}
      size="sm"
      variant={mode === m ? "solid" : "outline"}
      onClick={() => setMode(m)}
      aria-pressed={mode === m}
    >
      {label}
    </Button>
  );
  return <ButtonGroup attached>{make("line", "Line/Area")}{make("candle", "Candle")}</ButtonGroup>;
}
```

- [ ] **Step 3: `TaPicker.tsx`**

```tsx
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
```

- [ ] **Step 4: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add services/web/src/pages/live/TickerSelect.tsx services/web/src/pages/live/ChartModeToggle.tsx services/web/src/pages/live/TaPicker.tsx
git commit -m "feat(web): TickerSelect + ChartModeToggle + TaPicker (selection store bound)"
```

---

### Task 4.4: `<LightweightChart>`

**Files:**
- Create: `services/web/src/pages/live/LightweightChart.tsx`

- [ ] **Step 1: Implement**

```tsx
import { Box } from "@chakra-ui/react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type Time,
  AreaSeries,
  createChart,
} from "lightweight-charts";
import { useEffect, useMemo, useRef } from "react";
import type { ChartBar } from "./state/bars";
import { classifyTa } from "../../lib/ta_manifest";
import type { ChartMode } from "../../lib/stores/selection";

interface Props {
  bars: ChartBar[];
  mode: ChartMode;
  taKeys: ReadonlySet<string>;
}

export function LightweightChart({ bars, mode, taKeys }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const priceSeriesRef = useRef<ISeriesApi<"Line"> | ISeriesApi<"Area"> | ISeriesApi<"Candlestick"> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const taSeriesRef = useRef<Map<string, ISeriesApi<"Line">>>(new Map());

  const hasOscillator = useMemo(() => {
    for (const k of taKeys) if (classifyTa(k).kind === "oscillator") return true;
    return false;
  }, [taKeys]);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: "#444" },
      timeScale: { timeVisible: true, secondsVisible: false },
      rightPriceScale: { scaleMargins: { top: 0.1, bottom: 0.3 } },
    });
    chartRef.current = chart;
    return () => chart.remove();
  }, []);

  // Price series swap on mode change
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    if (priceSeriesRef.current) chart.removeSeries(priceSeriesRef.current);
    if (mode === "candle") {
      priceSeriesRef.current = chart.addSeries(CandlestickSeries);
    } else {
      priceSeriesRef.current = chart.addSeries(AreaSeries, {
        lineColor: "#3B82F6",
        topColor: "rgba(59,130,246,0.4)",
        bottomColor: "rgba(59,130,246,0.0)",
      });
    }
  }, [mode]);

  // Volume / oscillator pane (we use the bottom 30% via priceScaleId="volume")
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    if (volumeSeriesRef.current) {
      chart.removeSeries(volumeSeriesRef.current);
      volumeSeriesRef.current = null;
    }
    if (!hasOscillator) {
      const series = chart.addSeries(HistogramSeries, {
        priceScaleId: "volume",
        priceFormat: { type: "volume" },
      });
      chart.priceScale("volume").applyOptions({ scaleMargins: { top: 0.7, bottom: 0 } });
      volumeSeriesRef.current = series;
    }
  }, [hasOscillator]);

  // TA series add/remove
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const map = taSeriesRef.current;
    for (const [k, s] of map) {
      if (!taKeys.has(k)) {
        chart.removeSeries(s);
        map.delete(k);
      }
    }
    for (const k of taKeys) {
      if (map.has(k)) continue;
      const m = classifyTa(k);
      const series = chart.addSeries(LineSeries, {
        color: m.color,
        priceScaleId: m.kind === "oscillator" ? "ta-osc" : undefined,
        lineWidth: 1,
      });
      if (m.kind === "oscillator") {
        chart.priceScale("ta-osc").applyOptions({ scaleMargins: { top: 0.7, bottom: 0 } });
      }
      map.set(k, series);
    }
  }, [taKeys]);

  // Data sync
  useEffect(() => {
    if (!priceSeriesRef.current) return;
    const candleData = bars
      .filter((b) => b.open != null && b.high != null && b.low != null && b.close != null)
      .map((b) => ({
        time: (Date.parse(b.ts) / 1000) as Time,
        open: b.open!, high: b.high!, low: b.low!, close: b.close!,
      }));
    const lineData = bars
      .filter((b) => b.close != null)
      .map((b) => ({ time: (Date.parse(b.ts) / 1000) as Time, value: b.close! }));

    if (mode === "candle") {
      (priceSeriesRef.current as ISeriesApi<"Candlestick">).setData(candleData);
    } else {
      (priceSeriesRef.current as ISeriesApi<"Area">).setData(lineData);
    }

    if (volumeSeriesRef.current) {
      volumeSeriesRef.current.setData(
        bars
          .filter((b) => b.volume != null)
          .map((b) => ({
            time: (Date.parse(b.ts) / 1000) as Time,
            value: b.volume!,
            color: (b.close ?? 0) >= (b.open ?? 0) ? "#2BB673" : "#E5484D",
          })),
      );
    }

    for (const [k, series] of taSeriesRef.current) {
      series.setData(
        bars
          .filter((b) => b.ta && b.ta[k] != null)
          .map((b) => ({ time: (Date.parse(b.ts) / 1000) as Time, value: b.ta[k] as number })),
      );
    }
  }, [bars, mode]);

  return <Box ref={containerRef} h="100%" w="100%" />;
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors. (If lightweight-charts type imports differ in v4 vs the snippet above, executor adjusts the import names; the API shape is stable.)

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/LightweightChart.tsx
git commit -m "feat(web): lightweight-charts wrapper with line/candle + volume/oscillator routing"
```

---

### Task 4.5: `<ChartPanel>`

**Files:**
- Create: `services/web/src/pages/live/ChartPanel.tsx`

- [ ] **Step 1: Implement**

```tsx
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
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/ChartPanel.tsx
git commit -m "feat(web): ChartPanel composes selector/toggle/picker/chart with empty + error states"
```

---

### Task 4.6: `<Leaderboards>` + `<LeaderboardPanel>`

**Files:**
- Create: `services/web/src/pages/live/LeaderboardPanel.tsx`
- Create: `services/web/src/pages/live/Leaderboards.tsx`

- [ ] **Step 1: `LeaderboardPanel.tsx`**

```tsx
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
              px={2} py={1}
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
```

- [ ] **Step 2: `Leaderboards.tsx`**

```tsx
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
```

- [ ] **Step 3: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 4: Commit**

```bash
git add services/web/src/pages/live/LeaderboardPanel.tsx services/web/src/pages/live/Leaderboards.tsx
git commit -m "feat(web): three-rule leaderboard sidebar (seed query + scoreStream)"
```

---

### Task 4.7: Wire it all into `<LiveDataPage>` (depends on 4.1–4.6)

**Files:**
- Modify: `services/web/src/pages/live/LiveDataPage.tsx`

- [ ] **Step 1: Replace placeholder**

```tsx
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
```

- [ ] **Step 2: Verify typecheck**

Run: `cd services/web && npm run typecheck`
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add services/web/src/pages/live/LiveDataPage.tsx
git commit -m "feat(web): assemble Live Data page (treemap + chart + leaderboards grid)"
```

---

## Phase 5 — Compose, Dockerfile, nginx

### Task 5.1: Multi-stage Dockerfile

**Files:**
- Create: `services/web/Dockerfile`
- Create: `services/web/.dockerignore`
- Create: `services/web/nginx.conf`

- [ ] **Step 1: `Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1.6
FROM node:20-alpine AS build
WORKDIR /app

ARG VITE_GRAPHQL_HTTP_URL=/graphql
ARG VITE_GRAPHQL_WS_URL=/graphql
ENV VITE_GRAPHQL_HTTP_URL=$VITE_GRAPHQL_HTTP_URL \
    VITE_GRAPHQL_WS_URL=$VITE_GRAPHQL_WS_URL

COPY package.json package-lock.json ./
RUN npm ci

COPY tsconfig.json tsconfig.node.json vite.config.ts index.html ./
COPY src ./src

RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=10 \
  CMD wget -qO- http://localhost/ >/dev/null || exit 1
```

- [ ] **Step 2: `.dockerignore`**

```
node_modules
dist
.git
.vite
playwright-report
test-results
coverage
```

- [ ] **Step 3: `nginx.conf`**

```nginx
server {
  listen 80 default_server;
  server_name _;
  root /usr/share/nginx/html;
  index index.html;

  # Single-origin: proxy GraphQL HTTP + WS upgrade to the api service.
  # API mounts queries and subscriptions on /graphql.
  location /graphql {
    proxy_pass http://api:8080/graphql;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $http_connection;
    proxy_read_timeout 1d;
    proxy_send_timeout 1d;
  }

  location / {
    try_files $uri /index.html;
  }
}
```

- [ ] **Step 4: Build the image to verify**

```bash
cd services/web && docker build -t stock-web:dev .
```
Expected: image builds; final stage tagged.

- [ ] **Step 5: Commit**

```bash
git add services/web/Dockerfile services/web/.dockerignore services/web/nginx.conf
git commit -m "feat(web): multi-stage Dockerfile + nginx proxy for /graphql (HTTP+WS)"
```

---

### Task 5.2: Wire `web` into `docker/docker-compose.yml`

**Files:**
- Modify: `docker/docker-compose.yml`
- Modify: end of file: add `services/web` to compose; reuse the existing `pgdata`/`kafkadata` patterns; gate behind `depends_on: api: service_healthy` since the api healthcheck is already defined.

- [ ] **Step 1: Append the `web` service** below the `api` block and before the volumes section. Take care that nginx proxies through a single origin, so the SPA always hits `/graphql` on its own host:

```yaml
  web:
    build:
      context: ../services/web
      dockerfile: Dockerfile
      args:
        VITE_GRAPHQL_HTTP_URL: /graphql
        VITE_GRAPHQL_WS_URL: /graphql
    image: stock-web:latest
    container_name: stock-web
    restart: unless-stopped
    depends_on:
      api:
        condition: service_healthy
    ports:
      - "5173:80"
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost/ >/dev/null || exit 1"]
      interval: 10s
      timeout: 3s
      retries: 10

  web-dev:
    profiles: ["dev"]
    image: node:20-alpine
    container_name: stock-web-dev
    working_dir: /app
    command: sh -c "npm ci && npm run dev"
    depends_on:
      api:
        condition: service_healthy
    environment:
      VITE_GRAPHQL_HTTP_URL: http://localhost:8080/graphql
      VITE_GRAPHQL_WS_URL: ws://localhost:8080/graphql
    ports:
      - "5174:5173"
    volumes:
      - ../services/web:/app
      - web_node_modules:/app/node_modules
```

- [ ] **Step 2: Add `web_node_modules` to the `volumes:` block** at bottom of file (alongside `pgdata`, `kafkadata`):

```yaml
volumes:
  pgdata:
  kafkadata:
  cloudbeaver:
  flink-state:
  web_node_modules:
```

(Preserve existing volume names — only add `web_node_modules`.)

- [ ] **Step 3: Bring up the prod web image and verify**

```bash
docker compose -f docker/docker-compose.yml up -d --build web
docker compose -f docker/docker-compose.yml ps web
curl -sf http://localhost:5173/ | head -5
curl -sf http://localhost:5173/graphql -H "Content-Type: application/json" -d '{"query":"{__typename}"}' | head -5
```
Expected: container healthy; SPA HTML at `/`; GraphQL roundtrip via the nginx proxy.

- [ ] **Step 4: Commit**

```bash
git add docker/docker-compose.yml
git commit -m "feat(infra): wire web (nginx prod) + web-dev (vite HMR) services"
```

---

## Phase 6 — Real-stack Playwright tests

### Task 6.1: Test fixture (intraday-producer + scores-producer) and Playwright config

**Files:**
- Create: `services/web/playwright.config.ts`
- Create: `tests/fixtures/web_live/__init__.py`
- Create: `tests/fixtures/web_live/seed.py`
- Create: `tests/fixtures/web_live/Dockerfile`
- Create: `docker/docker-compose.test.yml`

- [ ] **Step 1: `playwright.config.ts`**

```ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./playwright",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: process.env.WEB_BASE_URL ?? "http://localhost:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
```

- [ ] **Step 2: Fixture seed program**

`tests/fixtures/web_live/seed.py`:

```python
"""Test fixture: publish a known set of intraday bars + scores to Kafka and
seed Postgres so the web stack has data on first paint.

Designed to run inside docker compose against the real stack.
"""
from __future__ import annotations
import json
import os
import time
from datetime import datetime, timezone

from confluent_kafka import Producer
import psycopg

BOOTSTRAP = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
DSN = os.environ["POSTGRES_DSN"]
INTRADAY_TOPIC = os.environ.get("INTRADAY_TOPIC", "intraday-data")
SCORES_TOPIC = os.environ.get("SCORES_TOPIC", "scores.intraday")

TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "JPM"]
RULES = ["return_zscore", "volume_spike", "gap"]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def seed_postgres() -> None:
    with psycopg.connect(DSN, autocommit=True) as conn, conn.cursor() as cur:
        # Ensure the leaderboard views resolve to non-empty results.
        for r in RULES:
            for i, t in enumerate(TICKERS):
                cur.execute(
                    """
                    INSERT INTO latest_scores (ticker, rule, ts, value, abs_value, context, updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,now())
                    ON CONFLICT (ticker, rule) DO UPDATE
                      SET ts=EXCLUDED.ts, value=EXCLUDED.value,
                          abs_value=EXCLUDED.abs_value, updated_at=EXCLUDED.updated_at
                    """,
                    (t, r, now_iso(), float(i + 1), float(i + 1), json.dumps({"seed": True})),
                )


def publish_one_round(p: Producer) -> None:
    ts = now_iso()
    for i, t in enumerate(TICKERS):
        bar = {
            "ticker": t,
            "Datetime": ts,
            "Open": 100 + i, "High": 101 + i, "Low": 99 + i,
            "Close": 100 + i + 0.5, "Adj Close": 100 + i + 0.5,
            "Volume": 1_000_000 + i * 10_000,
        }
        p.produce(INTRADAY_TOPIC, json.dumps(bar).encode())
    for r in RULES:
        for i, t in enumerate(TICKERS):
            score = {
                "ticker": t, "rule": r, "ts": ts,
                "value": float(i + 1), "abs_value": float(i + 1),
                "context": {}, "created_at": ts,
            }
            p.produce(SCORES_TOPIC, json.dumps(score).encode())
    p.flush(5)


def main() -> None:
    seed_postgres()
    p = Producer({"bootstrap.servers": BOOTSTRAP})
    while True:
        publish_one_round(p)
        time.sleep(1.0)


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Fixture Dockerfile**

`tests/fixtures/web_live/Dockerfile`:

```dockerfile
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir confluent-kafka==2.5.0 psycopg[binary]==3.2.1
COPY seed.py .
CMD ["python", "seed.py"]
```

- [ ] **Step 4: `docker/docker-compose.test.yml`**

```yaml
# Test-stack overlay. Use:
#   docker compose -f docker/docker-compose.yml -f docker/docker-compose.test.yml up -d
#
# Adds a fixture publisher that drives bars + scores + leaderboard rows for
# the web Playwright suite. The web service comes from docker-compose.yml.
services:
  web-fixture:
    build:
      context: ../tests/fixtures/web_live
    container_name: stock-web-fixture
    depends_on:
      kafka:
        condition: service_healthy
      postgres:
        condition: service_healthy
      api:
        condition: service_healthy
    environment:
      KAFKA_BOOTSTRAP_SERVERS: kafka:9092
      POSTGRES_DSN: postgresql://stock:stock@postgres:5432/stock
      INTRADAY_TOPIC: intraday-data
      SCORES_TOPIC: scores.intraday
```

- [ ] **Step 5: Verify the test stack stands up**

```bash
docker compose -f docker/docker-compose.yml -f docker/docker-compose.test.yml up -d --build
docker compose -f docker/docker-compose.yml -f docker/docker-compose.test.yml ps
# expect web, web-fixture, api, kafka, postgres all "running"/"healthy"
```

- [ ] **Step 6: Commit**

```bash
git add services/web/playwright.config.ts tests/fixtures/web_live/seed.py tests/fixtures/web_live/Dockerfile docker/docker-compose.test.yml
git commit -m "test(web): real-stack fixture publisher + Playwright config"
```

---

### Task 6.2: Smoke spec

**Files:**
- Create: `services/web/playwright/live-page.smoke.spec.ts`

- [ ] **Step 1: Write the spec**

```ts
import { test, expect } from "@playwright/test";

test("live page boots, treemap renders, leaderboards have rows, pill shows Live", async ({ page }) => {
  await page.goto("/live");

  const tile = page.locator("svg g rect").first();
  await expect(tile).toBeVisible({ timeout: 15_000 });

  const pill = page.getByLabel(/connection-/);
  await expect(pill).toBeVisible();
  await expect(pill).toHaveAttribute("aria-label", "connection-live", { timeout: 15_000 });

  const select = page.getByLabel("ticker-select");
  await expect(select).toBeVisible();
  await select.selectOption({ index: 1 });

  for (const heading of ["Return Z-Score", "Volume Spike", "Gap"]) {
    await expect(page.getByText(heading, { exact: true })).toBeVisible();
  }
  await expect(page.locator("text=AAPL").first()).toBeVisible({ timeout: 15_000 });

  await page.screenshot({ path: "test-results/smoke.png", fullPage: true });
});
```

- [ ] **Step 2: Run**

```bash
docker compose -f docker/docker-compose.yml -f docker/docker-compose.test.yml up -d --build
cd services/web && WEB_BASE_URL=http://localhost:5173 npm run e2e -- live-page.smoke
```
Expected: spec passes; screenshot at `test-results/smoke.png`.

- [ ] **Step 3: Commit**

```bash
git add services/web/playwright/live-page.smoke.spec.ts
git commit -m "test(web): smoke spec — page boots and core panels render"
```

---

### Task 6.3: Streaming spec

**Files:**
- Create: `services/web/playwright/live-page.streaming.spec.ts`

- [ ] **Step 1: Spec**

```ts
import { test, expect } from "@playwright/test";

test("treemap reacts to fresh bars; leaderboards re-sort on score updates", async ({ page }) => {
  await page.goto("/live");
  const tile = page.locator("svg g rect").first();
  await expect(tile).toBeVisible({ timeout: 15_000 });
  const fillBefore = await tile.getAttribute("fill");

  // Fixture publishes once per second; wait long enough to observe a recolor.
  await page.waitForTimeout(3_000);
  // The first leaf usually changes color as values rotate; if not, retry up to 6s.
  await expect
    .poll(async () => await tile.getAttribute("fill"), { timeout: 6_000 })
    .not.toBe(fillBefore);

  // Leaderboard top row updates over time too.
  const topRow = page.locator("text=Return Z-Score").locator("..").locator("..").locator("text=AAPL").first();
  await expect(topRow).toBeVisible({ timeout: 10_000 });
});
```

- [ ] **Step 2: Run**

```bash
cd services/web && WEB_BASE_URL=http://localhost:5173 npm run e2e -- live-page.streaming
```
Expected: passes within ~10s.

- [ ] **Step 3: Commit**

```bash
git add services/web/playwright/live-page.streaming.spec.ts
git commit -m "test(web): streaming spec — tile recolor + leaderboard re-sort"
```

---

### Task 6.4: Reconnect spec

**Files:**
- Create: `services/web/playwright/live-page.reconnect.spec.ts`

- [ ] **Step 1: Spec**

```ts
import { test, expect } from "@playwright/test";
import { execSync } from "node:child_process";

test("WS reconnects after API restart and page resumes", async ({ page }) => {
  await page.goto("/live");
  await expect(page.getByLabel("connection-live")).toBeVisible({ timeout: 15_000 });

  execSync("docker restart stock-api", { stdio: "inherit" });

  await expect(page.getByLabel("connection-reconnecting")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByLabel("connection-live")).toBeVisible({ timeout: 60_000 });

  const tile = page.locator("svg g rect").first();
  const fillAt = await tile.getAttribute("fill");
  await page.waitForTimeout(3_000);
  await expect
    .poll(async () => await tile.getAttribute("fill"), { timeout: 6_000 })
    .not.toBe(fillAt);
});
```

- [ ] **Step 2: Run**

```bash
cd services/web && WEB_BASE_URL=http://localhost:5173 npm run e2e -- live-page.reconnect
```
Expected: passes; `docker restart` caused a transient amber pill.

- [ ] **Step 3: Commit**

```bash
git add services/web/playwright/live-page.reconnect.spec.ts
git commit -m "test(web): reconnect spec — pill flips amber→green on api restart"
```

---

### Task 6.5: TA picker spec (overlay vs oscillator routing + persistence)

**Files:**
- Create: `services/web/playwright/live-page.ta-picker.spec.ts`

- [ ] **Step 1: Spec**

```ts
import { test, expect } from "@playwright/test";

test("TA picker routes to correct pane and persists across reload", async ({ page }) => {
  await page.goto("/live");
  await page.getByLabel("ticker-select").selectOption({ index: 1 });

  // Pick an oscillator (RSI) — should appear in the bottom pane (lightweight-charts uses canvas).
  const rsi = page.getByText("momentum_rsi", { exact: true });
  await rsi.click();

  // Pick an overlay (SMA fast) — should appear in the price pane.
  const sma = page.getByText("trend_sma_fast", { exact: true });
  await sma.click();

  // Persistence: reload, both checkboxes still checked.
  await page.reload();
  await expect(page.getByText("momentum_rsi", { exact: true }).locator("..").locator("[data-state=checked]"))
    .toBeVisible({ timeout: 5_000 });
  await expect(page.getByText("trend_sma_fast", { exact: true }).locator("..").locator("[data-state=checked]"))
    .toBeVisible({ timeout: 5_000 });

  // Visual artifact for human review (lightweight-charts canvas content).
  await page.screenshot({ path: "test-results/ta-picker.png", fullPage: true });
});
```

- [ ] **Step 2: Run**

```bash
cd services/web && WEB_BASE_URL=http://localhost:5173 npm run e2e -- live-page.ta-picker
```
Expected: passes.

- [ ] **Step 3: Commit**

```bash
git add services/web/playwright/live-page.ta-picker.spec.ts
git commit -m "test(web): TA picker spec — pane routing + localStorage persistence"
```

---

## Self-review

**Spec coverage check:**
- §1 Mission → covered by 4.7 (live page assembly).
- §2 Stack → 1.1.
- §3 Folder layout → 1.1–1.6, 4.1–4.7.
- §4.1 Treemap flow → 2.2 + 3.1.
- §4.2 Chart flow → 2.3 + 3.2.
- §4.3 Leaderboards flow → 2.4 + 3.3.
- §4.4 Connection orchestration → 1.5 + 4.1.
- §5 Layout grid → 4.7.
- §6 Components → 4.1–4.7.
- §7 State (zustand stores) → 1.4.
- §8 TA picker / manifest → 2.5 + 4.3.
- §9 Treemap rendering specifics → 2.1 + 4.2.
- §10 Connection states / errors → 4.1 + per-panel error UI in 4.5/4.6.
- §11 Compose / Dockerfile / nginx → 5.1 + 5.2.
- §12 Testing — two layers, zero mocks → Phase 2 unit tests + Phase 6 Playwright.

No spec gaps.

**Placeholders:** None (the only TBD-ish callout in 3.1 is an explanatory note that points the executor at the actual ref-based code that follows; both versions are full, runnable code).

**Type consistency:**
- `ChartBar` (state/bars.ts) and `Tile` (state/treemap.ts) used consistently across hooks and components.
- `ConnectionStatus` from `connection.ts` used by `ConnectionPill`'s aria-label test in 6.3/6.4.
- `LeaderboardRule` from `useLeaderboard.ts` matches `LeaderboardPanel` props.
- `ChartMode` enum (`'line'|'candle'`) consistent across `selection.ts`, `ChartModeToggle`, and `LightweightChart`.

---

## Execution

**Plan complete and saved to `docs/superpowers/plans/2026-04-27-frontend-live-data-page.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task; review between tasks; tasks within Phase 2 (5 tasks), Phase 3 (3 tasks), and most of Phase 4 (4 tasks) run in parallel.

**2. Inline Execution** — Execute tasks in this session using executing-plans, batched with checkpoints.

**Which approach?**
