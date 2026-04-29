import asyncio
from uuid import uuid4

from app.repositories.document_repository import DocumentRepository


class FakeSession:
    def __init__(self) -> None:
        self.add_calls = []
        self.commit_called = False
        self.refresh_calls = []

    def add(self, obj) -> None:
        self.add_calls.append(obj)

    async def commit(self) -> None:
        self.commit_called = True

    async def refresh(self, obj) -> None:
        self.refresh_calls.append(obj)


def test_create_document_metadata_persists_source() -> None:
    repository = DocumentRepository()
    session = FakeSession()

    document = asyncio.run(
        repository.create_document_metadata(
            session,
            knowledge_base_id=uuid4(),
            source_type="markdown",
            filename="intro.md",
            storage_path="s3://learnflow/path/intro.md",
            content_type="text/markdown",
            size_bytes=128,
            metadata_json={"object_name": "path/intro.md"},
            status="uploaded",
        )
    )

    assert len(session.add_calls) == 1
    assert session.commit_called is True
    assert session.refresh_calls == [document]
    assert document.original_filename == "intro.md"
    assert document.size_bytes == 128
    assert document.content_type == "text/markdown"
    assert document.status == "uploaded"
