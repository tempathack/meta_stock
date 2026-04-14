"""Local filesystem ``ArtifactStore``."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from services.training.base import ArtifactStore


class FilesystemArtifactStore(ArtifactStore):
    backend = "filesystem"

    def __init__(self, root: str) -> None:
        self._root = Path(root).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _path(self, uri: str) -> Path:
        parsed = urlparse(uri)
        if parsed.scheme == "file":
            return Path(parsed.path)
        return self._root / uri

    def put(self, uri: str, payload: bytes) -> None:
        path = self._path(uri)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    def get(self, uri: str) -> bytes:
        return self._path(uri).read_bytes()

    def exists(self, uri: str) -> bool:
        return self._path(uri).exists()

    def uri_for(
        self,
        family: str,
        ticker_or_pooled: str,
        model_id: str,
        horizon: int,
        filename: str,
    ) -> str:
        rel = f"{family}/{ticker_or_pooled}/{model_id}/horizon_{horizon}/{filename}"
        absolute = self._root / rel
        absolute.parent.mkdir(parents=True, exist_ok=True)
        return f"file://{absolute.as_posix()}"
