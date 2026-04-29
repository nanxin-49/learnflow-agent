from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.document_embedding_service import (
    DocumentEmbeddingError,
    DocumentNotFoundError as EmbeddingDocumentNotFoundError,
    document_embedding_service,
)
from app.services.document_service import (
    DocumentNotFoundError,
    KnowledgeBaseNotFoundError,
    document_service,
)


def test_document_upload_and_list_flow(monkeypatch) -> None:
    now = datetime.now(timezone.utc)
    document_id = uuid4()
    knowledge_base_id = uuid4()
    document_obj = SimpleNamespace(
        id=document_id,
        original_filename="intro.md",
        title="intro.md",
        status="uploaded",
        size_bytes=12,
        content_type="text/markdown",
        created_at=now,
    )

    async def override_get_db_session():
        yield object()

    async def upload_document(_session, _knowledge_base_id, _file):
        return document_obj

    async def list_documents(_session, _knowledge_base_id):
        return [document_obj]

    async def get_document_status(_session, _document_id):
        return "uploaded"

    monkeypatch.setattr(document_service, "upload_document", upload_document)
    monkeypatch.setattr(document_service, "list_documents", list_documents)
    monkeypatch.setattr(document_service, "get_document_status", get_document_status)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            upload_response = client.post(
                f"/api/knowledge-bases/{knowledge_base_id}/documents/upload",
                files={"file": ("intro.md", b"hello world!", "text/markdown")},
            )
            assert upload_response.status_code == 201
            assert upload_response.json()["document_id"] == str(document_id)
            assert upload_response.json()["filename"] == "intro.md"
            assert upload_response.json()["status"] == "uploaded"
            assert upload_response.json()["size"] == 12
            assert upload_response.json()["content_type"] == "text/markdown"

            list_response = client.get(f"/api/knowledge-bases/{knowledge_base_id}/documents")
            assert list_response.status_code == 200
            assert len(list_response.json()) == 1
            assert list_response.json()[0]["document_id"] == str(document_id)

            status_response = client.get(f"/api/documents/{document_id}/status")
            assert status_response.status_code == 200
            assert status_response.json() == {
                "document_id": str(document_id),
                "status": "uploaded",
            }
    finally:
        app.dependency_overrides.clear()


def test_document_upload_404_when_kb_missing(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def upload_document(_session, _knowledge_base_id, _file):
        raise KnowledgeBaseNotFoundError("Knowledge base not found")

    monkeypatch.setattr(document_service, "upload_document", upload_document)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/knowledge-bases/{uuid4()}/documents/upload",
                files={"file": ("intro.md", b"hello world!", "text/markdown")},
            )
            assert response.status_code == 404
            assert response.json() == {"detail": "Knowledge base not found"}
    finally:
        app.dependency_overrides.clear()


def test_document_process_and_list_chunks_flow(monkeypatch) -> None:
    document_id = uuid4()
    chunk_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def process_document(_session, _document_id):
        return {
            "document_id": document_id,
            "status": "parsed",
            "chunk_count": 1,
            "error_message": None,
        }

    async def list_document_chunks(_session, _document_id):
        return [
            SimpleNamespace(
                id=chunk_id,
                source_id=document_id,
                chunk_index=0,
                content="Chunk content",
                char_count=13,
                metadata_json={"parser": "basic_text_parser"},
                created_at=datetime.now(timezone.utc),
            )
        ]

    monkeypatch.setattr(document_service, "process_document", process_document)
    monkeypatch.setattr(document_service, "list_document_chunks", list_document_chunks)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            process_response = client.post(f"/api/documents/{document_id}/process")
            assert process_response.status_code == 200
            assert process_response.json() == {
                "document_id": str(document_id),
                "status": "parsed",
                "chunk_count": 1,
                "error_message": None,
            }

            chunks_response = client.get(f"/api/documents/{document_id}/chunks")
            assert chunks_response.status_code == 200
            assert len(chunks_response.json()) == 1
            assert chunks_response.json()[0]["id"] == str(chunk_id)
            assert chunks_response.json()[0]["document_id"] == str(document_id)
            assert chunks_response.json()[0]["chunk_index"] == 0
            assert chunks_response.json()[0]["content"] == "Chunk content"
            assert chunks_response.json()[0]["char_count"] == 13
    finally:
        app.dependency_overrides.clear()


def test_document_process_and_list_chunks_404(monkeypatch) -> None:
    missing_document_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def process_document(_session, _document_id):
        raise DocumentNotFoundError("Document not found")

    async def list_document_chunks(_session, _document_id):
        raise DocumentNotFoundError("Document not found")

    monkeypatch.setattr(document_service, "process_document", process_document)
    monkeypatch.setattr(document_service, "list_document_chunks", list_document_chunks)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            process_response = client.post(f"/api/documents/{missing_document_id}/process")
            assert process_response.status_code == 404
            assert process_response.json() == {"detail": "Document not found"}

            chunks_response = client.get(f"/api/documents/{missing_document_id}/chunks")
            assert chunks_response.status_code == 404
            assert chunks_response.json() == {"detail": "Document not found"}
    finally:
        app.dependency_overrides.clear()


def test_document_embed_flow(monkeypatch) -> None:
    document_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def embed_document(_session, _document_id):
        return {
            "document_id": document_id,
            "status": "embedded",
            "total_chunks": 5,
            "embedded_chunk_count": 3,
            "skipped_chunk_count": 2,
            "error_message": None,
        }

    monkeypatch.setattr(document_embedding_service, "embed_document", embed_document)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.post(f"/api/documents/{document_id}/embed")
            assert response.status_code == 200
            assert response.json() == {
                "document_id": str(document_id),
                "status": "embedded",
                "total_chunks": 5,
                "embedded_chunk_count": 3,
                "skipped_chunk_count": 2,
                "error_message": None,
            }
    finally:
        app.dependency_overrides.clear()


def test_document_embed_404_and_400(monkeypatch) -> None:
    missing_document_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def embed_not_found(_session, _document_id):
        raise EmbeddingDocumentNotFoundError("Document not found")

    monkeypatch.setattr(document_embedding_service, "embed_document", embed_not_found)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.post(f"/api/documents/{missing_document_id}/embed")
            assert response.status_code == 404
            assert response.json() == {"detail": "Document not found"}
    finally:
        app.dependency_overrides.clear()

    async def embed_failed(_session, _document_id):
        raise DocumentEmbeddingError("Embedding failed")

    monkeypatch.setattr(document_embedding_service, "embed_document", embed_failed)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.post(f"/api/documents/{missing_document_id}/embed")
            assert response.status_code == 400
            assert response.json() == {"detail": "Embedding failed"}
    finally:
        app.dependency_overrides.clear()
