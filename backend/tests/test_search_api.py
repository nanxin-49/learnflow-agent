from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.retrieval_service import RetrievalChunkResult, RetrievalError, retrieval_service


def test_search_api_returns_chunks(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def search_chunks(
        _session,
        *,
        query: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ):
        assert query == "langgraph basics"
        assert top_k == 2
        assert knowledge_base_id is not None
        assert document_id is None
        return [
            RetrievalChunkResult(
                chunk_id=uuid4(),
                document_id=uuid4(),
                chunk_index=0,
                content="LangGraph is a graph-based orchestration framework.",
                distance=0.12,
                metadata={"source": "unit"},
            )
        ]

    monkeypatch.setattr(retrieval_service, "search_chunks", search_chunks)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            payload = {
                "query": "langgraph basics",
                "top_k": 2,
                "knowledge_base_id": str(uuid4()),
            }
            response = client.post("/api/search", json=payload)
            assert response.status_code == 200
            body = response.json()
            assert "results" in body
            assert len(body["results"]) == 1
            assert body["results"][0]["chunk_index"] == 0
            assert body["results"][0]["distance"] == 0.12
    finally:
        app.dependency_overrides.clear()


def test_search_api_400(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def search_chunks(
        _session,
        *,
        query: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ):
        raise RetrievalError("Query text must not be empty.")

    monkeypatch.setattr(retrieval_service, "search_chunks", search_chunks)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            payload = {"query": "x", "top_k": 1}
            response = client.post("/api/search", json=payload)
            assert response.status_code == 400
            assert response.json() == {"detail": "Query text must not be empty."}
    finally:
        app.dependency_overrides.clear()
