"""CLI entrypoint: ``python -m services.consumer.run {intraday|historical|fred|alerts|scores}``."""

from __future__ import annotations

import argparse
import sys

from services.common.logging import configure_json_logging
from services.consumer import (
    AlertsConsumer,
    FredObservationsConsumer,
    HistoricalBarsConsumer,
    IntradayBarsConsumer,
    ScoresConsumer,
)

_KINDS = {
    "intraday": IntradayBarsConsumer,
    "historical": HistoricalBarsConsumer,
    "fred": FredObservationsConsumer,
    "alerts": AlertsConsumer,
    "scores": ScoresConsumer,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="services.consumer.run")
    parser.add_argument("kind", choices=sorted(_KINDS.keys()))
    args = parser.parse_args(argv)

    configure_json_logging()
    cls = _KINDS[args.kind]
    cls().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
