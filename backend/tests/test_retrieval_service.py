import asyncio
import math
from types import SimpleNamespace
from uuid import uuid4

from app.services.retrieval_service import RetrievalService


def _cosine_distance(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
    norm_a = math.sqrt(sum(a * a for a in vec_a)) or 1.0
    norm_b = math.sqrt(sum(b * b for b in vec_b)) or 1.0
    return 1.0 - (dot / (norm_a * norm_b))


class FakeEmbeddingProvider:
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        assert texts == ["query text"]
        return [[1.0, 0.0, 0.0]]


class FakeChunkRepository:
    def __init__(self, chunks) -> None:
        self.chunks = chunks
        self.last_call = None

    async def search_by_embedding(
        self,
        _session,
        *,
        query_embedding,
        top_k,
        knowledge_base_id,
        document_id,
    ):
        self.last_call = (query_embedding, top_k, knowledge_base_id, document_id)
        ranked = []
        for chunk in self.chunks:
            distance = _cosine_distance(query_embedding, chunk.embedding)
            ranked.append((chunk, distance))
        ranked.sort(key=lambda item: item[1])
        return ranked[:top_k]


def test_retrieval_service_returns_nearest_chunks() -> None:
    kb_id = uuid4()
    doc_id = uuid4()
    chunks = [
        SimpleNamespace(
            id=uuid4(),
            source_id=doc_id,
            chunk_index=0,
            content="closest",
            embedding=[1.0, 0.0, 0.0],
            metadata_json={"rank": 1},
        ),
        SimpleNamespace(
            id=uuid4(),
            source_id=doc_id,
            chunk_index=1,
            content="farther",
            embedding=[0.0, 1.0, 0.0],
            metadata_json={"rank": 2},
        ),
    ]
    repository = FakeChunkRepository(chunks)
    service = RetrievalService(
        chunk_repository=repository,
        embedding_provider=FakeEmbeddingProvider(),
    )

    results = asyncio.run(
        service.search_chunks(
            object(),
            query="query text",
            top_k=2,
            knowledge_base_id=kb_id,
            document_id=doc_id,
        )
    )

    assert len(results) == 2
    assert results[0].content == "closest"
    assert results[0].distance <= results[1].distance
    assert repository.last_call[1] == 2
    assert repository.last_call[2] == kb_id
    assert repository.last_call[3] == doc_id
