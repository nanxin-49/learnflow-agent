from uuid import uuid4

from app.services.qa_prompt_builder import QA_SYSTEM_PROMPT, build_qa_user_prompt
from app.services.retrieval_service import RetrievalChunkResult


def test_build_qa_prompt_contains_question_context_and_instructions() -> None:
    chunk = RetrievalChunkResult(
        chunk_id=uuid4(),
        document_id=uuid4(),
        chunk_index=1,
        content="LangGraph orchestrates agent workflows.",
        distance=0.2,
        metadata={"source": "unit"},
    )
    question = "What is LangGraph used for?"
    prompt = build_qa_user_prompt(question, [chunk])

    assert "Question:" in prompt
    assert question in prompt
    assert "Retrieved Context Chunks:" in prompt
    assert str(chunk.chunk_id) in prompt
    assert str(chunk.document_id) in prompt
    assert chunk.content in prompt
    assert "Use only the retrieved context." in prompt
    assert "cite supporting chunks using [chunk:" in QA_SYSTEM_PROMPT.lower()
