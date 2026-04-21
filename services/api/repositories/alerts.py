"""Read queries for ``alerts``, ``latest_scores``, and the leaderboard views."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

import asyncpg

from services.api.db import fetch

ALLOWED_RULES = {"return_zscore", "volume_spike", "gap"}
ALLOWED_ORDER_BY = {"value", "abs_value"}

LeaderView = Literal["v_top_return_zscore", "v_top_volume_spike", "v_top_gap"]


async def list_alerts(
    pool: asyncpg.Pool,
    tickers: list[str] | None,
    rules: list[str] | None,
    severity: str | None,
    frm: datetime | None,
    to: datetime | None,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    if rules and not set(rules).issubset(ALLOWED_RULES):
        raise ValueError(f"unknown rule(s): {set(rules) - ALLOWED_RULES}")

    clauses: list[str] = []
    args: list = []

    if tickers:
        args.append(tickers)
        clauses.append(f"ticker = ANY(${len(args)})")
    if rules:
        args.append(rules)
        clauses.append(f"rule = ANY(${len(args)})")
    if severity:
        args.append(severity)
        clauses.append(f"severity = ${len(args)}")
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
        "SELECT ticker, ts, rule, value, threshold, severity, context, created_at "
        f"FROM alerts {where} "
        "ORDER BY ts DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def list_latest_scores(
    pool: asyncpg.Pool,
    rule: str | None,
    tickers: list[str] | None,
    order_by: str,
    limit: int,
    offset: int,
) -> list[asyncpg.Record]:
    if rule is not None and rule not in ALLOWED_RULES:
        raise ValueError(f"unknown rule: {rule}")
    if order_by not in ALLOWED_ORDER_BY:
        raise ValueError(f"order_by must be one of {ALLOWED_ORDER_BY}")

    clauses: list[str] = []
    args: list = []
    if rule is not None:
        args.append(rule)
        clauses.append(f"rule = ${len(args)}")
    if tickers:
        args.append(tickers)
        clauses.append(f"ticker = ANY(${len(args)})")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    args.append(limit)
    lim_idx = len(args)
    args.append(offset)
    off_idx = len(args)

    sql = (
        "SELECT ticker, rule, ts, value, abs_value, context, updated_at "
        f"FROM latest_scores {where} "
        f"ORDER BY {order_by} DESC "
        f"LIMIT ${lim_idx} OFFSET ${off_idx}"
    )
    return await fetch(pool, sql, *args)


async def list_leaderboard(
    pool: asyncpg.Pool, view: LeaderView, limit: int
) -> list[asyncpg.Record]:
    if view not in ("v_top_return_zscore", "v_top_volume_spike", "v_top_gap"):
        raise ValueError(f"unknown leaderboard view: {view}")
    sql = (
        "SELECT ticker, ts, value, abs_value, context, updated_at "
        f"FROM {view} LIMIT $1"
    )
    return await fetch(pool, sql, limit)
