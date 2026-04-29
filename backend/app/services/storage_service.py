import io
from typing import Protocol
from urllib.parse import urlparse

from minio import Minio

from app.core.config import settings


class StorageService(Protocol):
    async def upload_bytes(
        self, *, object_name: str, data: bytes, content_type: str | None
    ) -> str: ...

    async def download_bytes(self, storage_path: str) -> bytes: ...


class MinioStorageService:
    def __init__(self) -> None:
        parsed = urlparse(settings.object_storage_endpoint)
        endpoint = parsed.netloc or parsed.path
        secure = parsed.scheme == "https"
        self.bucket_name = settings.object_storage_bucket
        self.client = Minio(
            endpoint,
            access_key=settings.object_storage_access_key,
            secret_key=settings.object_storage_secret_key,
            secure=secure,
        )

    async def _ensure_bucket_exists(self) -> None:
        exists = await self._run_in_thread(self.client.bucket_exists, self.bucket_name)
        if not exists:
            await self._run_in_thread(self.client.make_bucket, self.bucket_name)

    async def upload_bytes(
        self, *, object_name: str, data: bytes, content_type: str | None
    ) -> str:
        await self._ensure_bucket_exists()
        file_stream = io.BytesIO(data)
        await self._run_in_thread(
            self.client.put_object,
            self.bucket_name,
            object_name,
            file_stream,
            len(data),
            content_type=content_type or "application/octet-stream",
        )
        return f"s3://{self.bucket_name}/{object_name}"

    async def download_bytes(self, storage_path: str) -> bytes:
        bucket_name, object_name = self._parse_storage_path(storage_path)
        response = await self._run_in_thread(self.client.get_object, bucket_name, object_name)
        try:
            return await self._run_in_thread(response.read)
        finally:
            await self._run_in_thread(response.close)
            await self._run_in_thread(response.release_conn)

    def _parse_storage_path(self, storage_path: str) -> tuple[str, str]:
        if not storage_path.startswith("s3://"):
            raise ValueError(f"Unsupported storage path format: {storage_path}")
        path_without_scheme = storage_path[len("s3://") :]
        parts = path_without_scheme.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid storage path: {storage_path}")
        return parts[0], parts[1]

    async def _run_in_thread(self, func, *args, **kwargs):
        import asyncio

        return await asyncio.to_thread(func, *args, **kwargs)


storage_service: StorageService = MinioStorageService()
