from collections.abc import Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.document_repository import DocumentRepository
from app.services.llm_provider import LLMProvider, build_llm_provider
from app.services.retrieval_service import (
    RetrievalService,
    retrieval_service,
)
from app.workflows.qa_workflow import (
    KnowledgeBaseQAWorkflow,
    QAWorkflowError,
)


class RAGServiceError(Exception):
    pass


class RAGService:
    def __init__(
        self,
        *,
        retrieval: RetrievalService | None = None,
        llm_provider: LLMProvider | None = None,
        llm_provider_factory: Callable[[], LLMProvider] | None = None,
        document_repository: DocumentRepository | None = None,
        workflow: KnowledgeBaseQAWorkflow | None = None,
    ) -> None:
        self.retrieval = retrieval or retrieval_service
        self.llm_provider = llm_provider
        self.llm_provider_factory = llm_provider_factory or build_llm_provider
        self.document_repository = document_repository or DocumentRepository()
        self.workflow = workflow or KnowledgeBaseQAWorkflow(
            retrieval=self.retrieval,
            llm_provider=self.llm_provider,
            llm_provider_factory=self.llm_provider_factory,
            document_repository=self.document_repository,
        )

    async def ask(
        self,
        session: AsyncSession,
        *,
        question: str,
        top_k: int = 5,
        knowledge_base_id: UUID | None = None,
        document_id: UUID | None = None,
    ) -> dict:
        query = question.strip()
        if not query:
            raise RAGServiceError("Question must not be empty.")

        try:
            return await self.workflow.run(
                session,
                question=query,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                document_id=document_id,
            )
        except QAWorkflowError as exc:
            raise RAGServiceError(str(exc)) from exc


rag_service = RAGService()
