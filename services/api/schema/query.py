"""Root GraphQL Query — every persisted entity has a paginated read endpoint."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import strawberry
from strawberry.types import Info

from services.api.config import APIConfig
from services.api.repositories import alerts as alerts_repo
from services.api.repositories import bars as bars_repo
from services.api.repositories import fred as fred_repo
from services.api.repositories import training as training_repo
from services.api.schema.types_alerts import Alert, LeaderboardRow, Score
from services.api.schema.types_market import (
    FredObservation,
    HistoricalBar,
    IntradayBar,
)
from services.api.schema.types_training import (
    ModelPredictionLogEntry,
    Prediction,
    TrainedModel,
    TrainingRun,
)


def _cap(cfg: APIConfig, limit: int) -> int:
    if limit <= 0:
        return 1
    return min(limit, cfg.max_page_size)


def _ctx(info: Info) -> tuple[Any, APIConfig]:
    pool = info.context["pool"]
    cfg: APIConfig = info.context["cfg"]
    return pool, cfg


@strawberry.type
class Query:
    # ---------- universe ----------
    @strawberry.field
    def available_tickers(self) -> list[str]:
        """Canonical S&P 500 universe — single source of truth lives in
        services/common/tickers.py. Frontend queries this so the ticker
        dropdown reflects the same set the producer ingests from."""
        from services.common.tickers import SP500_TICKERS
        return list(SP500_TICKERS)

    # ---------- market data ----------
    @strawberry.field
    async def intraday_bars(
        self,
        info: Info,
        tickers: list[str] | None = None,
        frm: datetime | None = None,
        to: datetime | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[IntradayBar]:
        pool, cfg = _ctx(info)
        rows = await bars_repo.list_intraday_bars(
            pool, tickers, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [IntradayBar.from_row(r) for r in rows]

    @strawberry.field
    async def historical_bars(
        self,
        info: Info,
        tickers: list[str] | None = None,
        frm: datetime | None = None,
        to: datetime | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[HistoricalBar]:
        pool, cfg = _ctx(info)
        rows = await bars_repo.list_historical_bars(
            pool, tickers, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [HistoricalBar.from_row(r) for r in rows]

    @strawberry.field
    async def fred_observations(
        self,
        info: Info,
        indicators: list[str] | None = None,
        frm: date | None = None,
        to: date | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[FredObservation]:
        pool, cfg = _ctx(info)
        rows = await fred_repo.list_fred_observations(
            pool, indicators, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [FredObservation.from_row(r) for r in rows]

    # ---------- alerts / scores ----------
    @strawberry.field
    async def alerts(
        self,
        info: Info,
        tickers: list[str] | None = None,
        rules: list[str] | None = None,
        severity: str | None = None,
        frm: datetime | None = None,
        to: datetime | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[Alert]:
        pool, cfg = _ctx(info)
        rows = await alerts_repo.list_alerts(
            pool, tickers, rules, severity, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [Alert.from_row(r) for r in rows]

    @strawberry.field
    async def latest_scores(
        self,
        info: Info,
        rule: str | None = None,
        tickers: list[str] | None = None,
        order_by: str = "abs_value",
        limit: int = 100,
        offset: int = 0,
    ) -> list[Score]:
        pool, cfg = _ctx(info)
        rows = await alerts_repo.list_latest_scores(
            pool, rule, tickers, order_by, _cap(cfg, limit), max(offset, 0)
        )
        return [Score.from_row(r) for r in rows]

    @strawberry.field
    async def top_return_zscore(
        self, info: Info, limit: int = 20
    ) -> list[LeaderboardRow]:
        pool, cfg = _ctx(info)
        rows = await alerts_repo.list_leaderboard(
            pool, "v_top_return_zscore", _cap(cfg, limit)
        )
        return [LeaderboardRow.from_row(r) for r in rows]

    @strawberry.field
    async def top_volume_spike(
        self, info: Info, limit: int = 20
    ) -> list[LeaderboardRow]:
        pool, cfg = _ctx(info)
        rows = await alerts_repo.list_leaderboard(
            pool, "v_top_volume_spike", _cap(cfg, limit)
        )
        return [LeaderboardRow.from_row(r) for r in rows]

    @strawberry.field
    async def top_gap(self, info: Info, limit: int = 20) -> list[LeaderboardRow]:
        pool, cfg = _ctx(info)
        rows = await alerts_repo.list_leaderboard(pool, "v_top_gap", _cap(cfg, limit))
        return [LeaderboardRow.from_row(r) for r in rows]

    # ---------- training / predictions ----------
    @strawberry.field
    async def trained_models(
        self,
        info: Info,
        ticker: str | None = None,
        family: str | None = None,
        variant: str | None = None,
        horizon: int | None = None,
        active_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TrainedModel]:
        pool, cfg = _ctx(info)
        rows = await training_repo.list_trained_models(
            pool,
            ticker,
            family,
            variant,
            horizon,
            active_only,
            _cap(cfg, limit),
            max(offset, 0),
        )
        return [TrainedModel.from_row(r) for r in rows]

    @strawberry.field
    async def trained_model(
        self, info: Info, model_id: str
    ) -> TrainedModel | None:
        pool, _ = _ctx(info)
        row = await training_repo.get_trained_model(pool, model_id)
        return TrainedModel.from_row(row) if row is not None else None

    @strawberry.field
    async def training_runs(
        self,
        info: Info,
        status: str | None = None,
        frm: datetime | None = None,
        to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[TrainingRun]:
        pool, cfg = _ctx(info)
        rows = await training_repo.list_training_runs(
            pool, status, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [TrainingRun.from_row(r) for r in rows]

    @strawberry.field
    async def predictions(
        self,
        info: Info,
        model_id: str | None = None,
        ticker: str | None = None,
        frm: datetime | None = None,
        to: datetime | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[Prediction]:
        pool, cfg = _ctx(info)
        rows = await training_repo.list_predictions(
            pool, model_id, ticker, frm, to, _cap(cfg, limit), max(offset, 0)
        )
        return [Prediction.from_row(r) for r in rows]

    @strawberry.field
    async def model_prediction_log(
        self,
        info: Info,
        model_id: str | None = None,
        ticker: str | None = None,
        horizon: int | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ModelPredictionLogEntry]:
        pool, cfg = _ctx(info)
        rows = await training_repo.list_model_prediction_log(
            pool, model_id, ticker, horizon, _cap(cfg, limit), max(offset, 0)
        )
        return [ModelPredictionLogEntry.from_row(r) for r in rows]
