from typing import Protocol
from uuid import UUID

from redis.asyncio import Redis

from app.core.config import settings


class IngestionStatusStore(Protocol):
    async def set_document_status(self, document_id: UUID, status: str) -> None: ...

    async def get_document_status(self, document_id: UUID) -> str | None: ...


class RedisIngestionStatusStore:
    def __init__(self) -> None:
        self.client = Redis.from_url(settings.redis_url, decode_responses=True)

    @staticmethod
    def _status_key(document_id: UUID) -> str:
        return f"learnflow:documents:{document_id}:status"

    async def set_document_status(self, document_id: UUID, status: str) -> None:
        await self.client.set(self._status_key(document_id), status)

    async def get_document_status(self, document_id: UUID) -> str | None:
        result = await self.client.get(self._status_key(document_id))
        return result


class NoopIngestionStatusStore:
    async def set_document_status(self, document_id: UUID, status: str) -> None:
        return None

    async def get_document_status(self, document_id: UUID) -> str | None:
        return None


status_store: IngestionStatusStore = RedisIngestionStatusStore()

