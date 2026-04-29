from collections.abc import Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.document_chunk_repository import DocumentChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.services.embedding_provider import (
    EmbeddingProvider,
    EmbeddingProviderConfigError,
    EmbeddingProviderError,
    build_embedding_provider,
)
from app.services.status_store import IngestionStatusStore, status_store


class DocumentNotFoundError(Exception):
    pass


class DocumentEmbeddingError(Exception):
    pass


class DocumentEmbeddingService:
    def __init__(
        self,
        *,
        document_repository: DocumentRepository | None = None,
        chunk_repository: DocumentChunkRepository | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        embedding_provider_factory: Callable[[], EmbeddingProvider] | None = None,
        ingestion_status_store: IngestionStatusStore | None = None,
    ) -> None:
        self.document_repository = document_repository or DocumentRepository()
        self.chunk_repository = chunk_repository or DocumentChunkRepository()
        self.embedding_provider = embedding_provider
        self.embedding_provider_factory = embedding_provider_factory or build_embedding_provider
        self.ingestion_status_store = ingestion_status_store or status_store

    async def embed_document(
        self,
        session: AsyncSession,
        document_id: UUID,
        *,
        only_missing: bool = True,
    ) -> dict:
        document = await self.document_repository.get_document_by_id(session, document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found")

        all_chunks = await self.chunk_repository.list_chunks_for_embedding(
            session,
            document_id,
            only_missing=False,
        )
        if not all_chunks:
            raise DocumentEmbeddingError("Document has no chunks to embed.")

        target_chunks = await self.chunk_repository.list_chunks_for_embedding(
            session,
            document_id,
            only_missing=only_missing,
        )
        if not target_chunks:
            await self.document_repository.update_document_status(
                session,
                document=document,
                status="embedded",
                error_message=None,
            )
            await self._set_ingestion_status(document.id, "embedded")
            return {
                "document_id": document.id,
                "status": "embedded",
                "total_chunks": len(all_chunks),
                "embedded_chunk_count": 0,
                "skipped_chunk_count": len(all_chunks),
                "error_message": None,
            }

        await self.document_repository.update_document_status(
            session,
            document=document,
            status="embedding",
            error_message=None,
        )
        await self._set_ingestion_status(document.id, "embedding")

        try:
            provider = self._get_provider()
            chunk_embeddings: list[tuple[UUID, list[float]]] = []
            batch_size = max(1, settings.embedding_batch_size)
            for index in range(0, len(target_chunks), batch_size):
                batch = target_chunks[index : index + batch_size]
                vectors = await provider.embed_texts([chunk.content for chunk in batch])
                for chunk, vector in zip(batch, vectors, strict=True):
                    chunk_embeddings.append((chunk.id, vector))

            embedded_count = await self.chunk_repository.update_chunk_embeddings(
                session,
                chunk_embeddings=chunk_embeddings,
            )

            await self.document_repository.update_document_status(
                session,
                document=document,
                status="embedded",
                error_message=None,
            )
            await self._set_ingestion_status(document.id, "embedded")
            return {
                "document_id": document.id,
                "status": "embedded",
                "total_chunks": len(all_chunks),
                "embedded_chunk_count": embedded_count,
                "skipped_chunk_count": len(all_chunks) - len(target_chunks),
                "error_message": None,
            }
        except (EmbeddingProviderConfigError, EmbeddingProviderError, ValueError) as exc:
            await self.document_repository.update_document_status(
                session,
                document=document,
                status="failed",
                error_message=str(exc),
            )
            await self._set_ingestion_status(document.id, "failed")
            raise DocumentEmbeddingError(str(exc)) from exc
        except Exception as exc:
            await self.document_repository.update_document_status(
                session,
                document=document,
                status="failed",
                error_message=str(exc),
            )
            await self._set_ingestion_status(document.id, "failed")
            raise DocumentEmbeddingError(str(exc)) from exc

    def _get_provider(self) -> EmbeddingProvider:
        if self.embedding_provider is None:
            self.embedding_provider = self.embedding_provider_factory()
        return self.embedding_provider

    async def _set_ingestion_status(self, document_id: UUID, status: str) -> None:
        try:
            await self.ingestion_status_store.set_document_status(document_id, status)
        except Exception:
            pass


document_embedding_service = DocumentEmbeddingService()
