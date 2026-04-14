"""CLI entrypoint: ``python -m services.ingestion.run {intraday|historical|fred}``."""

from __future__ import annotations

import argparse
import sys

from services.common.logging import configure_json_logging
from services.ingestion import (
    FredHistoricalIngestion,
    HistoricalIngestion,
    IntradayIngestion,
)

_KINDS = {
    "intraday": IntradayIngestion,
    "historical": HistoricalIngestion,
    "fred": FredHistoricalIngestion,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="services.ingestion.run")
    parser.add_argument("kind", choices=sorted(_KINDS.keys()))
    args = parser.parse_args(argv)

    configure_json_logging()
    cls = _KINDS[args.kind]
    cls().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
