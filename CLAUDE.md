# Stock Prediction Platform — Rebuild

A from-scratch rebuild of the S&P 500 stock prediction platform. No legacy code is
imported or consulted — every design decision is made fresh in this repo.

---

## Mission (1-line)

Ingest S&P 500 market data → stream through Kafka → persist in PostgreSQL/TimescaleDB →
train all sklearn regressors via Kubeflow → serve predictions from FastAPI → visualize
in React. All on Minikube, GitOps-managed via Argo CD.

---

## Design Principles

1. **Production-grade, never pseudo-code.** Every service ships with a Dockerfile and
   Kubernetes manifests.
2. **Modular and reusable.** No god-files. Each component has a single responsibility.
   Prefer composition (base classes + mixins) over duplication.
3. **Idempotent writes** everywhere (Kafka consumers, DB upserts, pipeline steps).
4. **Env vars for all config.** No hardcoded secrets, URLs, or ports. Pydantic
   `BaseSettings` for typed config.
5. **Type hints + docstrings** on all public Python. Strict TS in frontend.
6. **Structured JSON logging** in every service.
7. **All ingested data goes through Kafka first** — never direct-to-DB writes from an
   ingestion source.

---

## Operating Rules

### GitOps / Argo CD

Once the cluster exists, it is Argo-managed. **Never** apply changes directly.

- K8s manifests, Helm values, and config changes are committed to this repo.
- Argo CD reconciles. Expect a 1–3 minute lag between merge and rollout.
- Read-only `kubectl` (`get`, `describe`, `logs`, `exec -it … --`) is fine.
- `kubectl apply`, `helm install`, `helm upgrade` are **forbidden** outside read flows.

### Frontend verification (Playwright MCP)

Any frontend-visible change is verified in a real browser before the task is called done.
Type checks and unit tests are not sufficient.

- `mcp__playwright__browser_navigate` → page under test
- `mcp__playwright__browser_snapshot` + `mcp__playwright__browser_take_screenshot`
- Exercise the specific feature and watch console for errors

### Secrets & configuration

- No secrets in Git. Use Kubernetes `Secret` objects sourced from `.env` / an External
  Secrets operator.
- Every service reads config via env vars. No `localhost` / `127.0.0.1` hardcoded — use
  in-cluster service DNS.

### Code standards

- **Python:** Black + Ruff; type hints on public functions; pytest.
- **TypeScript:** `strict: true`, `noUncheckedIndexedAccess: true`; ESLint + Prettier.
- **Commits:** conventional commits (`feat:`, `fix:`, `chore:`, `refactor:`).

### Testing

- Unit tests live next to the code they cover.
- Integration tests run against real Postgres + Kafka (docker-compose). **Never mock
  the DB** — mock/prod divergence masks migration breakage.
- E2E uses Playwright against a deployed preview.
