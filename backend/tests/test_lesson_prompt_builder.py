from uuid import uuid4

from app.services.lesson_prompt_builder import build_lesson_user_prompt
from app.services.retrieval_service import RetrievalChunkResult


def test_lesson_prompt_builder_contains_context_and_instructions() -> None:
    chunk = RetrievalChunkResult(
        chunk_id=uuid4(),
        document_id=uuid4(),
        chunk_index=2,
        content="LangGraph supports orchestrating multi-step LLM tasks.",
        distance=0.11,
        metadata={},
    )
    prompt = build_lesson_user_prompt(
        node_title="LangGraph Basics",
        node_description="Build graph workflows",
        key_concepts=["state", "nodes", "edges"],
        retrieved_chunks=[chunk],
    )

    assert "Create a lesson JSON with this shape" in prompt
    assert "LangGraph Basics" in prompt
    assert str(chunk.chunk_id) in prompt
    assert "Use only provided chunks" in prompt
    assert "Include chunk citations" in prompt

