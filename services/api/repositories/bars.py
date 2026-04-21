"""Read queries for ``intraday_bars`` and ``historical_bars``.

Column set is driven by :data:`services.common.ta_columns.BAR_ROW_COLUMNS` —
the DDL, the consumer upsert, and this reader all share the same source of
truth. Any TA column added to the ``ta`` pin flows through automatically.
"""

from __future__ import annotations

from datetime import datetime

import asyncpg

from services.api.db import fetch
from services.common.ta_columns import BAR_ROW_COLUMNS

# BAR_ROW_COLUMNS: ("ticker","ts", *OHLCV, *TA_COLUMNS) — exactly matches the table
_SELECT_COLS = ", ".join(BAR_ROW_COLUMNS)


async def _list_bars(
    pool: asyncpg.Pool,
    table: str,
    tickers: list[str] | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    if table not in ("intraday_bars", "historical_bars"):
        raise ValueError(f"invalid bars table: {table}")

    clauses: list[str] = []
    args: list = []

    if tickers:
        args.append(tickers)
        clauses.append(f"ticker = ANY(${len(args)})")
    if frm is not None:
        args.append(frm)
        clauses.append(f"ts >= ${len(args)}")
    if to is not None:
        args.append(to)
        clauses.append(f"ts <= ${len(args)}")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        f"SELECT {_SELECT_COLS} "
        f"FROM {table} {where} "
        f"ORDER BY ts DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def list_intraday_bars(
    pool: asyncpg.Pool,
    tickers: list[str] | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    return await _list_bars(pool, "intraday_bars", tickers, frm, to, limit, offset)


async def list_historical_bars(
    pool: asyncpg.Pool,
    tickers: list[str] | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    return await _list_bars(pool, "historical_bars", tickers, frm, to, limit, offset)
