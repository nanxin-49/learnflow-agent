import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.chunking_service import TextChunk
from app.services.document_service import (
    DocumentProcessingError,
    DocumentService,
)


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

    async def create_document_metadata(self, *_args, **_kwargs):
        raise NotImplementedError

    async def list_documents(self, *_args, **_kwargs):
        return []


class FakeChunkRepository:
    def __init__(self) -> None:
        self.saved_chunks = []

    async def replace_chunks(self, _session, *, document, chunks, parser_metadata):
        self.saved_chunks = chunks
        return [
            SimpleNamespace(
                source_id=document.id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                char_count=chunk.char_count,
                metadata_json=parser_metadata,
            )
            for chunk in chunks
        ]

    async def list_chunks_by_document_id(self, _session, _document_id):
        return []


class FakeStorage:
    async def upload_bytes(self, *, object_name: str, data: bytes, content_type: str | None):
        return f"s3://learnflow/{object_name}"

    async def download_bytes(self, _storage_path: str) -> bytes:
        return b"This is a parsed document for chunking tests."


class FakeStatusStore:
    def __init__(self) -> None:
        self.status_values: list[str] = []

    async def set_document_status(self, _document_id, status: str) -> None:
        self.status_values.append(status)

    async def get_document_status(self, _document_id):
        return self.status_values[-1] if self.status_values else None


class FakeParser:
    async def parse(self, *, filename: str, file_bytes: bytes, content_type: str | None = None):
        return SimpleNamespace(
            text=file_bytes.decode("utf-8"),
            metadata={"parser": "fake_parser", "filename": filename},
        )


class FailingParser:
    async def parse(self, *, filename: str, file_bytes: bytes, content_type: str | None = None):
        raise ValueError("parse failed")


class FakeChunker:
    def split(self, text: str):
        return [
            TextChunk(
                chunk_index=0,
                content=text,
                char_count=len(text),
                metadata={"start_char": 0, "end_char": len(text)},
            )
        ]


def test_process_document_status_transitions_and_chunk_persistence() -> None:
    document = SimpleNamespace(
        id=uuid4(),
        knowledge_base_id=uuid4(),
        storage_path="s3://learnflow/some-file.txt",
        original_filename="some-file.txt",
        title="some-file.txt",
        content_type="text/plain",
        status="uploaded",
        error_message=None,
    )
    repository = FakeDocumentRepository(document)
    chunk_repository = FakeChunkRepository()
    status_store = FakeStatusStore()
    service = DocumentService(
        repository=repository,
        chunk_repository=chunk_repository,
        storage=FakeStorage(),
        parser=FakeParser(),
        chunker=FakeChunker(),
        ingestion_status_store=status_store,
        kb_service=SimpleNamespace(get_knowledge_base=lambda *_args, **_kwargs: object()),
    )

    result = asyncio.run(service.process_document(object(), document.id))

    assert result["status"] == "parsed"
    assert result["chunk_count"] == 1
    assert repository.status_history == [("processing", None), ("parsed", None)]
    assert status_store.status_values == ["processing", "parsed"]
    assert len(chunk_repository.saved_chunks) == 1


def test_process_document_sets_failed_status_on_parser_error() -> None:
    document = SimpleNamespace(
        id=uuid4(),
        knowledge_base_id=uuid4(),
        storage_path="s3://learnflow/some-file.txt",
        original_filename="some-file.txt",
        title="some-file.txt",
        content_type="text/plain",
        status="uploaded",
        error_message=None,
    )
    repository = FakeDocumentRepository(document)
    status_store = FakeStatusStore()
    service = DocumentService(
        repository=repository,
        chunk_repository=FakeChunkRepository(),
        storage=FakeStorage(),
        parser=FailingParser(),
        chunker=FakeChunker(),
        ingestion_status_store=status_store,
        kb_service=SimpleNamespace(get_knowledge_base=lambda *_args, **_kwargs: object()),
    )

    with pytest.raises(ValueError):
        asyncio.run(service.process_document(object(), document.id))

    assert repository.status_history[-1][0] == "failed"
    assert repository.status_history[-1][1] == "parse failed"
    assert status_store.status_values[-1] == "failed"

