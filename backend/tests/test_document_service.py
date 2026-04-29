import asyncio
import io
from types import SimpleNamespace
from uuid import uuid4

import pytest
from starlette.datastructures import Headers, UploadFile

from app.services.document_service import DocumentService, KnowledgeBaseNotFoundError


class FakeDocumentRepository:
    def __init__(self) -> None:
        self.last_payload = None

    async def create_document_metadata(self, _session, **kwargs):
        self.last_payload = kwargs
        return SimpleNamespace(
            id=uuid4(),
            original_filename=kwargs["filename"],
            title=kwargs["filename"],
            status=kwargs["status"],
            size_bytes=kwargs["size_bytes"],
            content_type=kwargs["content_type"],
            created_at=SimpleNamespace(),
        )

    async def list_documents(self, _session, _knowledge_base_id):
        return []


class FakeStorage:
    async def upload_bytes(self, *, object_name: str, data: bytes, content_type: str | None):
        return f"s3://learnflow/{object_name}"


class FakeStatusStore:
    def __init__(self) -> None:
        self.status_map: dict[str, str] = {}

    async def set_document_status(self, document_id, status: str) -> None:
        self.status_map[str(document_id)] = status

    async def get_document_status(self, document_id):
        return self.status_map.get(str(document_id))


class FakeKBService:
    def __init__(self, exists: bool = True) -> None:
        self.exists = exists

    async def get_knowledge_base(self, _session, _knowledge_base_id):
        return object() if self.exists else None


def test_upload_document_success() -> None:
    repository = FakeDocumentRepository()
    status_store = FakeStatusStore()
    service = DocumentService(
        repository=repository,
        storage=FakeStorage(),
        ingestion_status_store=status_store,
        kb_service=FakeKBService(exists=True),
    )
    knowledge_base_id = uuid4()
    upload_file = UploadFile(
        file=io.BytesIO(b"hello world"),
        filename="lesson.md",
        headers=Headers({"content-type": "text/markdown"}),
    )

    document = asyncio.run(service.upload_document(object(), knowledge_base_id, upload_file))

    assert document.original_filename == "lesson.md"
    assert repository.last_payload is not None
    assert repository.last_payload["knowledge_base_id"] == knowledge_base_id
    assert repository.last_payload["size_bytes"] == 11
    assert repository.last_payload["source_type"] == "markdown"


def test_upload_document_knowledge_base_not_found() -> None:
    service = DocumentService(
        repository=FakeDocumentRepository(),
        storage=FakeStorage(),
        ingestion_status_store=FakeStatusStore(),
        kb_service=FakeKBService(exists=False),
    )
    upload_file = UploadFile(
        file=io.BytesIO(b"content"),
        filename="lesson.md",
        headers=Headers({"content-type": "text/markdown"}),
    )

    with pytest.raises(KnowledgeBaseNotFoundError):
        asyncio.run(service.upload_document(object(), uuid4(), upload_file))

