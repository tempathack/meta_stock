"""Read queries for ``fred_observations``."""

from __future__ import annotations

from datetime import date

import asyncpg

from services.api.db import fetch


async def list_fred_observations(
    pool: asyncpg.Pool,
    indicators: list[str] | None,
    frm: date | None,
    to: date | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    clauses: list[str] = []
    args: list = []

    if indicators:
        args.append(indicators)
        clauses.append(f"indicator = ANY(${len(args)})")
    if frm is not None:
        args.append(frm)
        clauses.append(f"obs_date >= ${len(args)}")
    if to is not None:
        args.append(to)
        clauses.append(f"obs_date <= ${len(args)}")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT indicator, obs_date, value, ingested_at "
        f"FROM fred_observations {where} "
        "ORDER BY obs_date DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)
