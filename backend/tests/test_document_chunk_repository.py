import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.repositories.document_chunk_repository import DocumentChunkRepository
from app.services.chunking_service import TextChunk


class FakeSession:
    def __init__(self) -> None:
        self.execute_calls = []
        self.add_all_calls = []
        self.commit_called = False

    async def execute(self, query) -> None:
        self.execute_calls.append(query)

    def add_all(self, rows) -> None:
        self.add_all_calls.append(rows)

    async def commit(self) -> None:
        self.commit_called = True


def test_replace_chunks_persists_chunk_rows() -> None:
    repository = DocumentChunkRepository()
    session = FakeSession()
    document = SimpleNamespace(id=uuid4(), knowledge_base_id=uuid4())
    chunks = [
        TextChunk(
            chunk_index=0,
            content="chunk one",
            char_count=9,
            metadata={"start_char": 0, "end_char": 9},
        ),
        TextChunk(
            chunk_index=1,
            content="chunk two",
            char_count=9,
            metadata={"start_char": 10, "end_char": 19},
        ),
    ]

    rows = asyncio.run(
        repository.replace_chunks(
            session,
            document=document,
            chunks=chunks,
            parser_metadata={"parser": "unit_test"},
        )
    )

    assert len(session.execute_calls) == 1
    assert len(session.add_all_calls) == 1
    assert len(session.add_all_calls[0]) == 2
    assert session.commit_called is True
    assert len(rows) == 2
    assert rows[0].source_id == document.id
    assert rows[0].char_count == 9

