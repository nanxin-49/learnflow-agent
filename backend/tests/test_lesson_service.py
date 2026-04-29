import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

from app.services.lesson_service import LessonService
from app.services.retrieval_service import RetrievalChunkResult


class FakeLearningRepository:
    def __init__(self, node) -> None:
        self.node = node
        self.created_lesson_payload = None

    async def get_learning_path_node_by_id(self, _session, _learning_path_node_id):
        return self.node

    async def create_lesson(self, _session, **kwargs):
        self.created_lesson_payload = kwargs
        now = SimpleNamespace()
        return SimpleNamespace(
            id=uuid4(),
            learning_path_node_id=kwargs["learning_path_node_id"],
            title=kwargs["title"],
            content_markdown=kwargs["content_markdown"],
            summary=kwargs["summary"],
            examples=kwargs["examples"],
            citations=kwargs["citations"],
            created_at=now,
            updated_at=now,
        )

    async def get_lesson_by_id(self, _session, _lesson_id):
        return None


class FakeRetrievalService:
    def __init__(self, chunks):
        self.chunks = chunks

    async def search_chunks(
        self,
        _session,
        *,
        query: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ):
        _ = query
        _ = top_k
        _ = knowledge_base_id
        _ = document_id
        return self.chunks


class FakeLLMProvider:
    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        _ = user_prompt
        return json.dumps(
            {
                "title": "LangGraph Lesson",
                "content_markdown": "LangGraph overview [chunk:abc].",
                "summary": "Summary text",
                "examples": ["ex1"],
            }
        )


def test_lesson_service_generates_lesson_with_citations() -> None:
    node_id = uuid4()
    node = SimpleNamespace(
        id=node_id,
        title="LangGraph Basics",
        description="Workflow fundamentals",
        key_concepts=["state", "nodes"],
        learning_path=SimpleNamespace(knowledge_base_id=uuid4()),
    )
    chunk = RetrievalChunkResult(
        chunk_id=uuid4(),
        document_id=uuid4(),
        chunk_index=0,
        content="LangGraph orchestrates workflows.",
        distance=0.2,
        metadata={},
    )

    repository = FakeLearningRepository(node)
    service = LessonService(
        learning_repository=repository,
        retrieval=FakeRetrievalService([chunk]),
        llm_provider=FakeLLMProvider(),
    )

    lesson = asyncio.run(
        service.generate_lesson(
            object(),
            learning_path_node_id=node_id,
            top_k=3,
        )
    )

    assert lesson.title == "LangGraph Lesson"
    assert "[chunk:abc]" in lesson.content_markdown
    assert len(lesson.citations) == 1
    assert lesson.citations[0]["chunk_id"] == str(chunk.chunk_id)
    assert repository.created_lesson_payload is not None
