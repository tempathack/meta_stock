"""S3 artifact store — stub for future MinIO/S3 wiring."""

from __future__ import annotations

from services.training.base import ArtifactStore


class S3ArtifactStore(ArtifactStore):
    backend = "s3"

    def __init__(self, bucket: str) -> None:
        self._bucket = bucket

    def put(self, uri: str, payload: bytes) -> None:
        raise NotImplementedError("S3ArtifactStore is a stub; wire MinIO/S3 when needed")

    def get(self, uri: str) -> bytes:
        raise NotImplementedError("S3ArtifactStore is a stub; wire MinIO/S3 when needed")

    def exists(self, uri: str) -> bool:
        raise NotImplementedError("S3ArtifactStore is a stub; wire MinIO/S3 when needed")

    def uri_for(
        self,
        family: str,
        ticker_or_pooled: str,
        model_id: str,
        horizon: int,
        filename: str,
    ) -> str:
        return (
            f"s3://{self._bucket}/{family}/{ticker_or_pooled}/{model_id}"
            f"/horizon_{horizon}/{filename}"
        )
