from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.rag_service import RAGServiceError, rag_service


def test_qa_api_returns_answer_and_sources(monkeypatch) -> None:
    document_id = uuid4()
    chunk_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def ask(
        _session,
        *,
        question: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ):
        assert question == "What is LangGraph?"
        assert top_k == 3
        return {
            "answer": "LangGraph orchestrates workflows. [chunk:123]",
            "sources": [
                {
                    "document_id": document_id or uuid4(),
                    "chunk_id": chunk_id,
                    "chunk_index": 0,
                    "score": 0.88,
                    "title": "LangGraph Guide",
                    "filename": "langgraph.md",
                }
            ],
            "retrieved_chunks": [
                {
                    "chunk_id": chunk_id,
                    "document_id": document_id or uuid4(),
                    "chunk_index": 0,
                    "content": "LangGraph helps orchestrate workflows.",
                    "distance": 0.12,
                    "metadata": {"source": "unit"},
                }
            ],
        }

    monkeypatch.setattr(rag_service, "ask", ask)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            payload = {
                "question": "What is LangGraph?",
                "top_k": 3,
                "knowledge_base_id": str(uuid4()),
            }
            response = client.post("/api/qa", json=payload)
            assert response.status_code == 200
            body = response.json()
            assert "answer" in body
            assert len(body["sources"]) == 1
            assert len(body["retrieved_chunks"]) == 1
            assert body["sources"][0]["chunk_id"] == str(chunk_id)
    finally:
        app.dependency_overrides.clear()


def test_qa_api_returns_400_on_service_error(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def ask(
        _session,
        *,
        question: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ):
        raise RAGServiceError("LLM provider misconfigured")

    monkeypatch.setattr(rag_service, "ask", ask)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            payload = {"question": "What is LangGraph?", "top_k": 3}
            response = client.post("/api/qa", json=payload)
            assert response.status_code == 400
            assert response.json() == {"detail": "LLM provider misconfigured"}
    finally:
        app.dependency_overrides.clear()
