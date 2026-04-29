import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.services.retrieval_service import RetrievalChunkResult
from app.workflows.qa_workflow import KnowledgeBaseQAWorkflow


class FakeRetrievalService:
    def __init__(self, results: list[RetrievalChunkResult]) -> None:
        self.results = results

    async def search_chunks(
        self,
        _session,
        *,
        query: str,
        top_k: int,
        knowledge_base_id,
        document_id,
    ) -> list[RetrievalChunkResult]:
        _ = query
        _ = top_k
        _ = knowledge_base_id
        _ = document_id
        return self.results


class FakeLLMProvider:
    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        _ = user_prompt
        return "Grounded answer from workflow. [chunk:xyz]"


class FakeDocumentRepository:
    def __init__(self, documents: dict) -> None:
        self.documents = documents

    async def get_documents_by_ids(self, _session, document_ids):
        return {doc_id: self.documents.get(doc_id) for doc_id in document_ids}


def test_qa_workflow_returns_answer_and_citations() -> None:
    document_id = uuid4()
    chunk = RetrievalChunkResult(
        chunk_id=uuid4(),
        document_id=document_id,
        chunk_index=0,
        content="LangGraph orchestrates step-by-step QA workflows.",
        distance=0.15,
        metadata={"source": "unit"},
    )
    workflow = KnowledgeBaseQAWorkflow(
        retrieval=FakeRetrievalService([chunk]),
        llm_provider=FakeLLMProvider(),
        document_repository=FakeDocumentRepository(
            {
                document_id: SimpleNamespace(
                    id=document_id,
                    title="QA Notes",
                    original_filename="qa.md",
                )
            }
        ),
    )

    result = asyncio.run(
        workflow.run(
            object(),
            question="How does QA workflow run?",
            top_k=3,
            knowledge_base_id=uuid4(),
        )
    )

    assert result["answer"].startswith("Grounded answer")
    assert len(result["sources"]) == 1
    assert result["sources"][0]["document_id"] == document_id
    assert len(result["retrieved_chunks"]) == 1

