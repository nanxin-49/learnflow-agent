from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.document_chunk_repository import DocumentChunkRepository
from app.services.embedding_provider import (
    EmbeddingProvider,
    EmbeddingProviderConfigError,
    EmbeddingProviderError,
    build_embedding_provider,
)


class RetrievalError(Exception):
    pass


@dataclass
class RetrievalChunkResult:
    chunk_id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    distance: float
    metadata: dict


class RetrievalService:
    def __init__(
        self,
        *,
        chunk_repository: DocumentChunkRepository | None = None,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self.chunk_repository = chunk_repository or DocumentChunkRepository()
        self.embedding_provider = embedding_provider

    async def search_chunks(
        self,
        session: AsyncSession,
        *,
        query: str,
        top_k: int = 5,
        knowledge_base_id: UUID | None = None,
        document_id: UUID | None = None,
    ) -> list[RetrievalChunkResult]:
        query_text = query.strip()
        if not query_text:
            raise RetrievalError("Query text must not be empty.")
        if top_k <= 0:
            raise RetrievalError("top_k must be greater than 0.")

        try:
            provider = self._get_provider()
            vectors = await provider.embed_texts([query_text])
            query_embedding = vectors[0]
            rows = await self.chunk_repository.search_by_embedding(
                session,
                query_embedding=query_embedding,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                document_id=document_id,
            )
        except (EmbeddingProviderConfigError, EmbeddingProviderError, ValueError) as exc:
            raise RetrievalError(str(exc)) from exc

        results: list[RetrievalChunkResult] = []
        for chunk, distance in rows:
            results.append(
                RetrievalChunkResult(
                    chunk_id=chunk.id,
                    document_id=chunk.source_id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    distance=float(distance),
                    metadata=chunk.metadata_json or {},
                )
            )
        return results

    def _get_provider(self) -> EmbeddingProvider:
        if self.embedding_provider is None:
            self.embedding_provider = build_embedding_provider()
        return self.embedding_provider


retrieval_service = RetrievalService()
