"""asyncpg pool factory for the API service.

Every resolver takes a pool from FastAPI's request context. Pool lifecycle
is owned by the FastAPI lifespan in :mod:`services.api.main`.
"""

from __future__ import annotations

from typing import Any

import asyncpg

from services.api.config import APIConfig


async def create_pool(cfg: APIConfig) -> asyncpg.Pool:
    async def init(conn: asyncpg.Connection) -> None:
        await conn.execute(
            f"SET statement_timeout = {cfg.db_statement_timeout_sec * 1000}"
        )

    return await asyncpg.create_pool(
        dsn=cfg.postgres_dsn,
        min_size=cfg.db_pool_min,
        max_size=cfg.db_pool_max,
        init=init,
    )


async def fetch(pool: asyncpg.Pool, sql: str, *args: Any) -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(sql, *args)


async def fetchrow(pool: asyncpg.Pool, sql: str, *args: Any) -> asyncpg.Record | None:
    async with pool.acquire() as conn:
        return await conn.fetchrow(sql, *args)
