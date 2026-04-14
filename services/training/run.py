"""CLI entrypoint: ``python -m services.training.run {train|list-families|list-models}``."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from services.common.logging import configure_json_logging
from services.training.config import TrainingConfig
from services.training.families import FamilyRegistry  # noqa: F401 — triggers discovery
from services.training.orchestrator import TrainingOrchestrator


log = logging.getLogger("training.cli")


def cmd_train(_: argparse.Namespace) -> int:
    cfg = TrainingConfig()
    orch = TrainingOrchestrator(cfg)
    results = orch.train()
    log.info("training run complete", extra={"n_models_trained": len(results)})
    return 0


def cmd_list_families(_: argparse.Namespace) -> int:
    out = {fam: FamilyRegistry.variants(fam) for fam in FamilyRegistry.families()}
    print(json.dumps(out, indent=2))
    return 0


def cmd_list_models(args: argparse.Namespace) -> int:
    cfg = TrainingConfig()
    orch = TrainingOrchestrator(cfg)
    rows = orch.list_models(ticker=args.ticker, family=args.family)
    print(json.dumps(rows, indent=2, default=str))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="services.training.run")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("train", help="full sweep: families × variants × horizons")
    sub.add_parser("list-families", help="show registered families + variants")

    p_list = sub.add_parser("list-models", help="show trained models from Postgres")
    p_list.add_argument("--ticker", default=None)
    p_list.add_argument("--family", default=None)

    args = parser.parse_args(argv)
    configure_json_logging()

    if args.cmd == "train":
        return cmd_train(args)
    if args.cmd == "list-families":
        return cmd_list_families(args)
    if args.cmd == "list-models":
        return cmd_list_models(args)
    parser.error(f"unknown command: {args.cmd}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
