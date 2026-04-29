import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.document_embedding_service import (
    DocumentEmbeddingError,
    DocumentEmbeddingService,
)
from app.services.embedding_provider import EmbeddingProviderError


class FakeDocumentRepository:
    def __init__(self, document) -> None:
        self.document = document
        self.status_history: list[tuple[str, str | None]] = []

    async def get_document_by_id(self, _session, _document_id):
        return self.document

    async def update_document_status(self, _session, *, document, status, error_message=None):
        document.status = status
        document.error_message = error_message
        self.status_history.append((status, error_message))
        return document


class FakeChunkRepository:
    def __init__(self, chunks) -> None:
        self.chunks = chunks
        self.updated: list[tuple] = []

    async def list_chunks_for_embedding(self, _session, _document_id, *, only_missing: bool):
        if not only_missing:
            return list(self.chunks)
        return [chunk for chunk in self.chunks if chunk.embedding is None]

    async def update_chunk_embeddings(self, _session, *, chunk_embeddings):
        self.updated.extend(chunk_embeddings)
        mapping = {chunk_id: embedding for chunk_id, embedding in chunk_embeddings}
        for chunk in self.chunks:
            if chunk.id in mapping:
                chunk.embedding = mapping[chunk.id]
        return len(chunk_embeddings)


class FakeStatusStore:
    def __init__(self) -> None:
        self.status_values: list[str] = []

    async def set_document_status(self, _document_id, status: str) -> None:
        self.status_values.append(status)

    async def get_document_status(self, _document_id):
        return self.status_values[-1] if self.status_values else None


class FakeEmbeddingProvider:
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), 0.0, 0.0, 0.0] for text in texts]


class FailingEmbeddingProvider:
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingProviderError("provider failed")


def _build_chunk(content: str, embedding=None):
    return SimpleNamespace(
        id=uuid4(),
        source_id=uuid4(),
        chunk_index=0,
        content=content,
        embedding=embedding,
        metadata_json={},
    )


def test_embed_document_persists_vectors_and_status_transitions() -> None:
    document = SimpleNamespace(
        id=uuid4(),
        status="parsed",
        error_message=None,
    )
    chunks = [
        _build_chunk("chunk one"),
        _build_chunk("chunk two"),
        _build_chunk("already embedded", embedding=[1.0, 0.0, 0.0, 0.0]),
    ]
    repository = FakeDocumentRepository(document)
    chunk_repository = FakeChunkRepository(chunks)
    status_store = FakeStatusStore()
    service = DocumentEmbeddingService(
        document_repository=repository,
        chunk_repository=chunk_repository,
        embedding_provider=FakeEmbeddingProvider(),
        ingestion_status_store=status_store,
    )

    result = asyncio.run(service.embed_document(object(), document.id))

    assert result["status"] == "embedded"
    assert result["total_chunks"] == 3
    assert result["embedded_chunk_count"] == 2
    assert result["skipped_chunk_count"] == 1
    assert repository.status_history == [("embedding", None), ("embedded", None)]
    assert status_store.status_values == ["embedding", "embedded"]
    assert len(chunk_repository.updated) == 2


def test_embed_document_skips_when_all_chunks_already_embedded() -> None:
    document = SimpleNamespace(
        id=uuid4(),
        status="parsed",
        error_message=None,
    )
    chunks = [
        _build_chunk("a", embedding=[1.0, 0.0, 0.0, 0.0]),
        _build_chunk("b", embedding=[0.0, 1.0, 0.0, 0.0]),
    ]
    repository = FakeDocumentRepository(document)
    chunk_repository = FakeChunkRepository(chunks)
    status_store = FakeStatusStore()
    service = DocumentEmbeddingService(
        document_repository=repository,
        chunk_repository=chunk_repository,
        embedding_provider=FakeEmbeddingProvider(),
        ingestion_status_store=status_store,
    )

    result = asyncio.run(service.embed_document(object(), document.id))

    assert result["embedded_chunk_count"] == 0
    assert result["skipped_chunk_count"] == 2
    assert repository.status_history == [("embedded", None)]
    assert status_store.status_values == ["embedded"]


def test_embed_document_sets_failed_status_when_provider_fails() -> None:
    document = SimpleNamespace(
        id=uuid4(),
        status="parsed",
        error_message=None,
    )
    chunks = [_build_chunk("will fail")]
    repository = FakeDocumentRepository(document)
    chunk_repository = FakeChunkRepository(chunks)
    status_store = FakeStatusStore()
    service = DocumentEmbeddingService(
        document_repository=repository,
        chunk_repository=chunk_repository,
        embedding_provider=FailingEmbeddingProvider(),
        ingestion_status_store=status_store,
    )

    with pytest.raises(DocumentEmbeddingError):
        asyncio.run(service.embed_document(object(), document.id))

    assert repository.status_history[-1] == ("failed", "provider failed")
    assert status_store.status_values[-1] == "failed"
