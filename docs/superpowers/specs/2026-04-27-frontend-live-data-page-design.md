# Frontend — Live Data Page (design)

**Status:** approved 2026-04-27
**Scope:** first page of the new web frontend (`services/web/`). Future pages
(Models, Alerts, etc.) will be designed and added one at a time.

## 1. Mission

A single-page operator console showing the live S&P market in three coordinated
views:

- **Treemap** of the streaming intraday universe, sized by session dollar volume
  and colored by intraday percent change.
- **Per-ticker chart panel** with a dropdown selector, a line/area+volume vs.
  candlestick toggle, and a multi-select TA picker that routes indicators to
  overlay or oscillator panes automatically.
- **Three top-20 leaderboards** (Return Z-Score, Volume Spike, Gap) seeded by
  HTTP queries and updated live via the `scoreStream` subscription.

Reads only — the API has no mutations and the page introduces none.

## 2. Stack

- React 18 + TypeScript (strict, `noUncheckedIndexedAccess`).
- Chakra UI v3.
- Vite (build), Nginx (serve in prod image).
- urql + `graphql-ws` (subscriptions).
- `lightweight-charts` (TradingView) for both chart modes.
- visx + `d3-hierarchy` for the treemap; `d3-scale` + `d3-interpolate` for color.
- react-router v6 for the app shell.
- zustand (two tiny stores) for UI state.
- graphql-codegen for typed operations against the running API.
- Vitest + Playwright for tests; no mocking libraries.

## 3. Folder layout (new code)

```
services/web/
  Dockerfile                     multi-stage: node-build → nginx-serve
  package.json
  tsconfig.json                  strict + noUncheckedIndexedAccess
  vite.config.ts
  index.html
  nginx.conf                     proxies /graphql + /graphql-ws to the api service
  src/
    main.tsx                     mounts <ChakraProvider/> <UrqlProvider/> <RouterProvider/>
    app/
      router.tsx                 only /live route in v1
      shell.tsx                  header (logo · nav · status pill) + outlet
      providers.tsx              theme + urql client + connection store glue
    lib/
      gql/
        client.ts                urql client + subscriptionExchange(graphql-ws)
        operations.ts            typed query/subscription documents
        generated.ts             graphql-codegen output (committed)
      stores/
        connection.ts            zustand: 'live' | 'idle' | 'reconnecting' | 'disconnected'
        selection.ts             zustand+persist: selectedTicker, chartMode, taSelection
      ta_manifest.ts             static TA → {category, kind, color} map + classifyTa()
    pages/
      live/
        LiveDataPage.tsx         composes the four panels into the page grid
        Treemap.tsx              visx treemap (size = $vol, color = %change)
        ChartPanel.tsx           dropdown + mode toggle + TA picker + chart
        TickerSelect.tsx         Chakra Select sourced from treemap universe
        ChartModeToggle.tsx      ButtonGroup: line/area+volume | candlestick
        TaPicker.tsx             grouped checkboxes bound to selectionStore
        LightweightChart.tsx     thin wrapper over lightweight-charts
        Leaderboards.tsx         right-sidebar wrapper (3 stacked panels)
        LeaderboardPanel.tsx     one rule's top-20 list
        ConnectionPill.tsx       header status indicator
        LastUpdate.tsx           per-panel timestamp readout
        useLiveBars.ts           hook: backfill query + intradayBarStream merge
        useLeaderboard.ts        hook: seed query + scoreStream merge per rule
        useTreemapData.ts        hook: aggregate latest bars from intradayBarStream
        state/
          treemap.ts             pure: applyBar, initialState
          bars.ts                pure: mergeBars (ts-keyed dedup)
          leaderboard.ts         pure: applyScore (upsert + sort + truncate)
  test/                          Vitest pure-function tests
  playwright/                    real-stack browser tests
```

## 4. Data flows

Each flow is owned by exactly one hook. Hooks own subscriptions; reducers are
pure and live in `pages/live/state/`.

### 4.1 Treemap (`useTreemapData`)

- Subscribes to `intradayBarStream(tickers: null)` on mount; the stream itself
  defines the universe.
- In-memory `Map<ticker, { sessionOpen, dollarVolumeSession, lastBar }>`.
- On each incoming bar:
  - first bar of the session for that ticker → set `sessionOpen = open`,
    `dollarVolumeSession = close × volume`;
  - else → `dollarVolumeSession += close × volume`, replace `lastBar`.
- `pctChange = (close − sessionOpen) / sessionOpen`.
- Stream updates are coalesced into one re-render every **250 ms** to avoid
  layout thrash.
- Returns `Tile[] = { ticker, dollarVolumeSession, pctChange, lastBarTs }`.
  Tiles with `dollarVolumeSession ≤ 0` are excluded.

### 4.2 Chart panel (`useLiveBars`)

Triggered on `selectedTicker` change.

1. **Backfill.** Run `intradayBars(tickers: [ticker], frm: today00:00UTC)`;
   populate the chart series synchronously.
2. **Live.** Mount `intradayBarStream(tickers: [ticker])`; append to the same
   series.
3. **Dedup.** Bars are keyed by `ts`; a streamed bar with a `ts` already
   present overwrites (handles late updates / republishes).
4. TA values come from the same bar payloads' `ta` JSON map; the picker just
   selects which keys to render.
5. Chart updates throttled to ~10 fps via `requestAnimationFrame`.

### 4.3 Leaderboards (`useLeaderboard`)

One instance per rule (`return_zscore`, `volume_spike`, `gap`).

1. **Seed.** Run the matching top-20 query (`topReturnZscore`,
   `topVolumeSpike`, `topGap`) on mount.
2. **Live.** Subscribe to `scoreStream(rules: [<rule>])`. On each message:
   upsert by `ticker`, re-sort by `absValue desc`, truncate to 20.
3. The three panels share **one** underlying `scoreStream` subscription
   (urql cache + filter), so we open one socket per page, not three.

### 4.4 Connection orchestration

- One urql `Client` with `subscriptionExchange` over `graphql-ws`.
- `graphql-ws` configured with `retryAttempts: Infinity` and exponential
  backoff (250 ms → 5 s cap).
- Client emits `connecting | connected | closed` events into `connectionStore`.
- On `connected` after a `closed` (i.e. a reconnect), every hook that has an
  initial fetch observes the transition and `refetch()`es it: `useLiveBars`
  re-runs its `intradayBars` backfill; each `useLeaderboard` re-runs its
  top-20 seed query. Subscriptions resubscribe automatically. `useTreemapData`
  has no initial query — it simply resumes consuming from the resubscribed
  stream.

## 5. Layout

CSS-grid with two breakpoints (Chakra `Grid`).

### ≥ lg (1280 px+)

```
┌──────────────────────────────────────────────────────────────┐
│  Header: logo · nav("Live Data") · ConnectionPill             │  56 px
├──────────────────────────────────────────┬───────────────────┤
│  Treemap (~40 vh)                        │                    │
├──────────────────────────────────────────┤   Leaderboards    │
│  ChartPanel:                             │   sidebar          │
│   [Ticker ▾]  [Line/Area | Candle]       │   3 stacked        │
│   [TA picker — wrap]                     │   top-20 panels    │
│   ┌── price pane ──┐                     │   each scrollable  │
│   └────────────────┘                     │   to 20 rows       │
│   ┌── volume / oscillator pane ──┐       │                    │
│   └────────────────────────────────┘     │                    │
│   "Last update: HH:MM:SS"                │   "Last update: …"│
└──────────────────────────────────────────┴───────────────────┘
```

`grid-template-columns: 1fr 320px;` · `grid-template-rows: auto 40vh 1fr;`
Sidebar spans `grid-row: 2 / span 2`.

### < lg

Sidebar collapses to a fourth full-width row below the chart; the page
scrolls vertically.

## 6. Components

- **`<Shell>`** — header with app title, single nav item ("Live Data"),
  `<ConnectionPill>`. Color mode toggle in the header (light default).
- **`<Treemap>`** — visx `<Treemap>` inside `<ParentSize>`. Size accessor
  `tile.dollarVolumeSession`; fill `colorScale(pctChange)`.
  Header strip above shows live universe count and `<LastUpdate>`.
- **`<ChartPanel>`** — `<TickerSelect>` + `<ChartModeToggle>` + `<TaPicker>` +
  `<LightweightChart>` + `<LastUpdate>`. The select is sourced from
  `Object.keys(treemap state)` sorted alphabetically (with the currently
  selected ticker always present).
- **`<LightweightChart>`** — two panes (price + bottom). TA series are routed
  by `classifyTa(key).kind`: `overlay` → price pane, `oscillator` →
  bottom pane. Volume histogram occupies the bottom pane **only when** no
  oscillator is selected; with an oscillator active, latest-bar volume moves
  to a top-left chip on the price pane.
- **`<Leaderboards>`** — `Stack` of three `<LeaderboardPanel>`s.
- **`<LeaderboardPanel>`** — header (rule name + `<LastUpdate>`) + a list of
  20 rows (rank, ticker, signed value, dim absValue). 20 items doesn't need
  virtualization; rows are plain Chakra `Box`es with subtle hover bg.
- **`<ConnectionPill>`** — `Tag` with colored dot + label
  (Live green, Idle gray, Reconnecting amber, Disconnected red). Pulses only
  when Live.

### Theme

Chakra v3 `defineConfig` with `up.500` (green), `down.500` (red),
`neutral.500` (gray). Status pill, treemap, chart, and leaderboards all use
this single source of truth.

## 7. State

Two zustand stores. Components subscribe via selectors so toggling a TA does
not re-render the treemap.

### 7.1 `connectionStore`

`{ status, lastEventAt }`. Mutated only by the urql client wrapper. Read by
`<ConnectionPill>` and by every `use*` hook so each panel can mark itself
stale (dim) when `status !== 'live'`.

### 7.2 `selectionStore`

`{ selectedTicker, chartMode, taSelection }`. Persisted to `localStorage`
under `stockplatform.live.v1` (zustand `persist` middleware with a custom
JSON (de)serializer for the `Set`). Defaults: `selectedTicker = null`,
`chartMode = 'line'`, `taSelection = TA_DEFAULTS = {sma_20, ema_50, rsi_14}`.

The schema version `v1` allows breaking the persisted shape later by bumping
the key.

## 8. TA picker

Source of truth for TA names: a static manifest in
`services/web/src/lib/ta_manifest.ts` mirroring `services/common/ta_columns`'s
`TA_FIELDS`. Each entry assigns:

- `category`: Trend | Momentum | Volatility | Volume | Other
- `kind`: `overlay` (price-scale) | `oscillator` (bottom pane)
- `color`: token from the Chakra theme

`classifyTa(key)` returns `{ category, kind, color }` with a fallback
`{ category: 'Other', kind: 'overlay', color: 'gray' }` for unknown keys, so
new backend TAs never crash the UI before the manifest is updated.

`<TaPicker>` renders one section per category as a wrapping group of Chakra
`Checkbox`es. `<LightweightChart>` consumes the selection and decides which
pane each series renders into per the rules in Section 6.

## 9. Treemap rendering specifics

- visx `<Treemap>` over `d3-hierarchy.treemap()` with `treemapSquarify`
  (default).
- One synthetic root → one node per ticker. No sector grouping in v1.
- Color: `d3-scale.scaleDiverging(d3-interpolate.interpolateRdYlGn)`,
  domain `[-0.05, 0, 0.05]`, clamped at the ends.
- Staleness dim (per-tile): tiles with `Date.now() - lastBarTs > 60_000 ms`
  render at `opacity: 0.5`. This is independent of the global WS connection
  status — a tile can be stale even while the socket is Live (just no bars
  arriving for that ticker), and conversely a tile is not auto-dimmed merely
  because the socket is Reconnecting.
- Tile content breakpoints:
  - ≥ 80×40 px: ticker (bold, ~14 px) + `±X.XX%` (~12 px)
  - ≥ 40×24 px: ticker only (~10 px)
  - smaller: no text
- Auto-luminance text color so contrast holds across the heat range.
- `paddingInner: 1` (1 px gutter); no outer padding.
- Empty universe → centered Chakra `Spinner` + "Waiting for first bars…".
- Layout perf budget: ≤ 4 layouts/sec at ≤ ~250 nodes; well within
  interactive limits. No animated transitions.

## 10. Connection states & error handling

| State          | Meaning                                                          | Pill         |
|----------------|------------------------------------------------------------------|--------------|
| Live           | WS connected and `Date.now() - lastEventAt < 30 s`               | green, pulsing |
| Idle           | WS connected, no events for ≥ 30 s                               | gray, static  |
| Reconnecting   | WS in retry loop                                                 | amber         |
| Disconnected   | WS retries exhausted (reserved; current backoff is infinite)     | red           |

Per-panel `<LastUpdate>` shows `HH:MM:SS` local time with a tooltip giving
the full ISO timestamp + relative "X seconds ago".

### HTTP query failures

- urql `error` is surfaced to the owning component as a per-panel error card
  (Chakra `Alert`) with a `Retry` button calling `refetch()`.
- A failed seed query never takes down the whole page; sibling panels remain
  live.

### Empty states

- Treemap, no bars yet → spinner + waiting message.
- Chart, ticker selected but backfill is empty → "No bars for {TICKER} today"
  + hint that live updates will appear when they arrive; subscription stays
  attached.
- Leaderboard seed empty → "No scores yet" + retry.

### Catastrophic errors

A top-level `<ErrorBoundary>` in the shell catches unhandled React errors and
renders a Chakra `Alert` with a reload button and a collapsible stack trace.
Per-panel errors normalize through hooks and never bubble here.

### Logging

urql `errorExchange` logs all GraphQL/network errors to the console with
`{ op, name, code, message }`. No remote logging in v1.

## 11. Compose, Dockerfile, dev workflow

### Compose

```yaml
web:
  build: ./services/web
  ports: ["5173:80"]
  environment:
    VITE_GRAPHQL_HTTP_URL: http://api:8080/graphql
    VITE_GRAPHQL_WS_URL: ws://api:8080/graphql
  depends_on: [api]
```

A `web-dev` profile mounts `services/web/src` and runs `vite dev` for HMR.

### Dockerfile

Multi-stage:

1. `node:20-alpine` → `npm ci && npm run build`.
2. `nginx:1.27-alpine` serves `dist` with `nginx.conf` proxying `/graphql`
   (both HTTP and the WebSocket upgrade for subscriptions — the API mounts
   queries and subscriptions on the same path) to the api service. Single
   browser origin in every environment removes CORS from the picture.

### Dev modes

- **Default:** `docker compose --profile dev up` — full stack with HMR.
- **Standalone frontend:** `cd services/web && npm run dev`, pointed at a
  local or compose-managed api.

### Codegen

`npm run codegen` — graphql-codegen against the running API. Runs as a
pre-build step and the output is committed.

## 12. Testing — two layers, zero mocks

The project rule (CLAUDE.md): integration tests run against real Postgres +
Kafka. Mocking the data layer is forbidden. Applied here:

### 12.1 Pure-function unit tests (Vitest)

Only logic without I/O collaborators. No urql, no `graphql-ws`, no MSW.

- Color scale: `pctChangeColor` clamping behavior at ±0.05 and beyond.
- Treemap reducer (`state/treemap.ts`): `applyBar` accumulation, session-open
  lock-in, `pctChange` math.
- Bars merge (`state/bars.ts`): `mergeBars` ts-keyed overwrite + sort.
- Leaderboard reducer (`state/leaderboard.ts`): upsert by ticker, sort by
  `absValue desc`, truncate to 20.
- TA manifest: `classifyTa` known-key + fallback semantics.
- `selectionStore` persistence: `Set` round-trip + schema-version key.

Hooks are NOT unit-tested in isolation; they are exercised end-to-end below.

### 12.2 Real-stack browser tests (Playwright via the existing MCP)

Fixture: `docker-compose.test.yml` brings up `postgres + kafka + api + web`
plus `tests/fixtures/intraday-producer/` which publishes a known set of bars
and scores onto real Kafka topics and seeds Postgres for backfill +
leaderboard responses.

- `live-page.smoke.spec.ts` — load `/live`, treemap renders ≥ 1 tile, pick
  ticker, chart paints, leaderboards have rows, status pill = Live.
- `live-page.streaming.spec.ts` — fixture publishes a fresh bar mid-test;
  assert tile color updates within 1.5 s; publish a fresh score; assert
  leaderboard re-sorts.
- `live-page.reconnect.spec.ts` — restart the api container; assert pill
  Reconnecting → Live; assert subsequent fixture bars resume appending.
- `live-page.ta-picker.spec.ts` — toggle a TA; assert series renders in the
  expected pane (overlay vs oscillator); reload; assert selection
  persisted.

Each spec snapshots a screenshot artifact for human review. Per CLAUDE.md
this is the gating verification — type checks alone are not sufficient.

### 12.3 CI hooks

- `npm run test` — Vitest pure-function suite (fast).
- `npm run typecheck` — `tsc --noEmit`.
- `npm run lint` — ESLint + Prettier check.
- `npm run codegen` — graphql-codegen against the running API.
- `npm run e2e` — Playwright against `docker-compose.test.yml` (slower; CI
  job + local pre-merge).

## 13. Out of scope (v1)

- Mobile-specific layout beyond the responsive collapse described above
  (this is a desktop-first operator page).
- Drag-to-reorder, panel resize handles, panel show/hide.
- URL-synced state and deep-linking to a ticker.
- Multi-tab localStorage sync.
- K8s manifests for the web service (separate task; will mirror the api
  manifests when the cluster is wired).
- Visual-regression CI (Playwright screenshots are the v1 visual gate).
- Bundle-size budget gate, accessibility CI gate, remote error reporting.
- Sector-grouped two-level treemap (revisit when universe > ~500 tickers).
- Treemap interaction (clickable tiles, hover tooltips) — explicitly chosen
  to keep the heatmap read-only in v1.
- Authentication / authorization — internal cluster, no auth in v1.

## 14. Pages that follow this one

This spec covers only the Live Data page. Future pages (Models, Alerts,
historical explorer, etc.) will each get their own brainstorming →
spec → plan cycle. The shell, router, theme, urql client, and connection
store created here are the platform every future page will plug into.
