"""CLI entrypoint: ``python -m services.api.run``.

Reads :class:`APIConfig` from the environment and starts uvicorn on
``(host, port)`` with the GraphQL + WebSocket transports enabled.
"""

from __future__ import annotations

import uvicorn

from services.api.config import APIConfig
from services.api.main import create_app


def main() -> None:
    cfg = APIConfig()  # type: ignore[call-arg]
    app = create_app(cfg)
    uvicorn.run(
        app,
        host=cfg.host,
        port=cfg.port,
        log_level=cfg.log_level.lower(),
        ws="websockets",
    )


if __name__ == "__main__":
    main()
