import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.services.rag_service import RAGService
from app.services.retrieval_service import RetrievalChunkResult


class FakeRetrievalService:
    def __init__(self, results: list[RetrievalChunkResult]) -> None:
        self.results = results
        self.calls = []

    async def search_chunks(
        self,
        _session,
        *,
        query: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ) -> list[RetrievalChunkResult]:
        self.calls.append((query, top_k, knowledge_base_id, document_id))
        return self.results


class FakeLLMProvider:
    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.calls = []

    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.answer


class FakeDocumentRepository:
    def __init__(self, docs: dict) -> None:
        self.docs = docs

    async def get_documents_by_ids(self, _session, document_ids):
        return {doc_id: self.docs.get(doc_id) for doc_id in document_ids}


def test_rag_service_returns_answer_and_sources() -> None:
    document_id = uuid4()
    chunk = RetrievalChunkResult(
        chunk_id=uuid4(),
        document_id=document_id,
        chunk_index=0,
        content="LangGraph can orchestrate multi-step workflows.",
        distance=0.12,
        metadata={"source": "unit"},
    )
    retrieval = FakeRetrievalService([chunk])
    llm = FakeLLMProvider("LangGraph is used for workflow orchestration. [chunk:abc]")
    documents = {
        document_id: SimpleNamespace(
            id=document_id,
            title="LangGraph Notes",
            original_filename="langgraph.md",
        )
    }
    service = RAGService(
        retrieval=retrieval,
        llm_provider=llm,
        document_repository=FakeDocumentRepository(documents),
    )

    result = asyncio.run(
        service.ask(
            object(),
            question="What is LangGraph for?",
            top_k=3,
            knowledge_base_id=uuid4(),
            document_id=None,
        )
    )

    assert "answer" in result
    assert result["answer"].startswith("LangGraph is used")
    assert len(result["sources"]) == 1
    assert result["sources"][0]["document_id"] == document_id
    assert result["sources"][0]["title"] == "LangGraph Notes"
    assert result["sources"][0]["filename"] == "langgraph.md"
    assert len(result["retrieved_chunks"]) == 1
    assert retrieval.calls[0][0] == "What is LangGraph for?"
    assert len(llm.calls) == 1


def test_rag_service_returns_not_enough_information_when_no_chunks() -> None:
    retrieval = FakeRetrievalService([])
    llm = FakeLLMProvider("should not be called")
    service = RAGService(
        retrieval=retrieval,
        llm_provider=llm,
        document_repository=FakeDocumentRepository({}),
    )

    result = asyncio.run(
        service.ask(
            object(),
            question="Unknown question",
            top_k=3,
            knowledge_base_id=None,
            document_id=None,
        )
    )

    assert "not have enough information" in result["answer"]
    assert result["sources"] == []
    assert result["retrieved_chunks"] == []
    assert llm.calls == []
