"""FastAPI application for the GraphQL API.

The app lifespan owns:
- ``asyncpg.Pool`` shared by every query resolver
- ``KafkaBus`` shared by every subscription resolver

Health probes:
- ``/healthz`` — always 200, process-level liveness
- ``/readyz``  — 200 only when pool is usable and Kafka bus task is alive
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Response
from strawberry.fastapi import GraphQLRouter

from services.api.config import APIConfig
from services.api.db import create_pool
from services.api.kafka_bus import KafkaBus
from services.api.schema import schema
from services.common.logging import configure_json_logging

log = logging.getLogger(__name__)


def create_app(cfg: APIConfig | None = None) -> FastAPI:
    cfg = cfg or APIConfig()  # type: ignore[call-arg]
    configure_json_logging(cfg.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        log.info("api_starting", extra={"host": cfg.host, "port": cfg.port})
        pool = await create_pool(cfg)
        bus = KafkaBus(cfg=cfg)
        await bus.start()
        app.state.pool = pool
        app.state.bus = bus
        try:
            yield
        finally:
            await bus.stop()
            await pool.close()
            log.info("api_stopped")

    app = FastAPI(title="stock-platform-api", lifespan=lifespan)

    async def get_context(request: Any = None, ws: Any = None) -> dict[str, Any]:
        return {
            "pool": app.state.pool,
            "bus": app.state.bus,
            "cfg": cfg,
        }

    graphql_app = GraphQLRouter(
        schema,
        context_getter=get_context,
        graphql_ide="graphiql" if cfg.graphiql else None,
    )
    app.include_router(graphql_app, prefix="/graphql")

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz(response: Response) -> dict[str, Any]:
        pool = getattr(app.state, "pool", None)
        bus: KafkaBus | None = getattr(app.state, "bus", None)
        db_ok = False
        if pool is not None:
            try:
                async with pool.acquire() as conn:
                    await conn.fetchval("SELECT 1")
                db_ok = True
            except Exception:  # noqa: BLE001
                db_ok = False
        bus_ok = bool(bus and bus.is_running())
        body = {"db": db_ok, "kafka_bus": bus_ok}
        if not (db_ok and bus_ok):
            response.status_code = 503
        return body

    return app
