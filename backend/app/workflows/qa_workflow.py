from collections.abc import Callable
from typing import TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.document_repository import DocumentRepository
from app.services.llm_provider import (
    LLMProvider,
    LLMProviderConfigError,
    LLMProviderError,
    build_llm_provider,
)
from app.services.qa_prompt_builder import QA_SYSTEM_PROMPT, build_qa_user_prompt
from app.services.retrieval_service import (
    RetrievalChunkResult,
    RetrievalError,
    RetrievalService,
    retrieval_service,
)


class QAWorkflowError(Exception):
    pass


class QAWorkflowState(TypedDict, total=False):
    session: AsyncSession
    question: str
    top_k: int
    knowledge_base_id: UUID | None
    document_id: UUID | None
    retrieved_chunks: list[RetrievalChunkResult]
    answer: str
    sources: list[dict]
    retrieved_chunk_payloads: list[dict]
    error: str


class KnowledgeBaseQAWorkflow:
    def __init__(
        self,
        *,
        retrieval: RetrievalService | None = None,
        llm_provider: LLMProvider | None = None,
        llm_provider_factory: Callable[[], LLMProvider] | None = None,
        document_repository: DocumentRepository | None = None,
    ) -> None:
        self.retrieval = retrieval or retrieval_service
        self.llm_provider = llm_provider
        self.llm_provider_factory = llm_provider_factory or build_llm_provider
        self.document_repository = document_repository or DocumentRepository()
        self.graph = self._build_graph()

    async def run(
        self,
        session: AsyncSession,
        *,
        question: str,
        top_k: int = 5,
        knowledge_base_id: UUID | None = None,
        document_id: UUID | None = None,
    ) -> dict:
        initial_state: QAWorkflowState = {
            "session": session,
            "question": question,
            "top_k": top_k,
            "knowledge_base_id": knowledge_base_id,
            "document_id": document_id,
        }
        result = await self.graph.ainvoke(initial_state)
        error_message = result.get("error")
        if error_message:
            raise QAWorkflowError(error_message)
        return {
            "answer": result.get("answer", ""),
            "sources": result.get("sources", []),
            "retrieved_chunks": result.get("retrieved_chunk_payloads", []),
        }

    def _build_graph(self):
        graph_builder = StateGraph(QAWorkflowState)
        graph_builder.add_node("retrieve_chunks", self._retrieve_chunks)
        graph_builder.add_node("generate_answer", self._generate_answer)
        graph_builder.add_node("build_citations", self._build_citations)
        graph_builder.add_node("not_enough_information", self._not_enough_information)
        graph_builder.add_node("pass_error", self._pass_error)

        graph_builder.add_edge(START, "retrieve_chunks")
        graph_builder.add_conditional_edges(
            "retrieve_chunks",
            self._route_after_retrieve,
            {
                "generate_answer": "generate_answer",
                "not_enough_information": "not_enough_information",
                "error": "pass_error",
            },
        )
        graph_builder.add_conditional_edges(
            "generate_answer",
            self._route_after_generation,
            {
                "build_citations": "build_citations",
                "error": "pass_error",
            },
        )
        graph_builder.add_edge("build_citations", END)
        graph_builder.add_edge("not_enough_information", END)
        graph_builder.add_edge("pass_error", END)
        return graph_builder.compile()

    async def _retrieve_chunks(self, state: QAWorkflowState) -> QAWorkflowState:
        try:
            chunks = await self.retrieval.search_chunks(
                state["session"],
                query=state["question"],
                top_k=state.get("top_k", 5),
                knowledge_base_id=state.get("knowledge_base_id"),
                document_id=state.get("document_id"),
            )
        except RetrievalError as exc:
            return {"error": str(exc), "retrieved_chunks": []}
        return {"retrieved_chunks": chunks}

    async def _generate_answer(self, state: QAWorkflowState) -> QAWorkflowState:
        chunks = state.get("retrieved_chunks", [])
        prompt = build_qa_user_prompt(state["question"], chunks)
        try:
            provider = self._get_provider()
            answer = await provider.generate(
                system_prompt=QA_SYSTEM_PROMPT,
                user_prompt=prompt,
            )
        except (LLMProviderConfigError, LLMProviderError) as exc:
            return {"error": str(exc)}
        return {"answer": answer}

    async def _build_citations(self, state: QAWorkflowState) -> QAWorkflowState:
        chunks = state.get("retrieved_chunks", [])
        doc_ids = list({chunk.document_id for chunk in chunks})
        documents = await self.document_repository.get_documents_by_ids(
            state["session"], doc_ids
        )

        sources: list[dict] = []
        retrieved_chunk_payloads: list[dict] = []
        for chunk in chunks:
            document = documents.get(chunk.document_id)
            score = max(0.0, 1.0 - float(chunk.distance))
            sources.append(
                {
                    "document_id": chunk.document_id,
                    "chunk_id": chunk.chunk_id,
                    "chunk_index": chunk.chunk_index,
                    "score": score,
                    "title": getattr(document, "title", None) if document else None,
                    "filename": getattr(document, "original_filename", None)
                    if document
                    else None,
                }
            )
            retrieved_chunk_payloads.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "distance": chunk.distance,
                    "metadata": chunk.metadata,
                }
            )
        return {
            "sources": sources,
            "retrieved_chunk_payloads": retrieved_chunk_payloads,
        }

    async def _not_enough_information(self, _state: QAWorkflowState) -> QAWorkflowState:
        return {
            "answer": "I do not have enough information in the selected context to answer this question.",
            "sources": [],
            "retrieved_chunk_payloads": [],
        }

    async def _pass_error(self, state: QAWorkflowState) -> QAWorkflowState:
        return {"error": state.get("error", "Unknown QA workflow error")}

    @staticmethod
    def _route_after_retrieve(state: QAWorkflowState) -> str:
        if state.get("error"):
            return "error"
        if not state.get("retrieved_chunks"):
            return "not_enough_information"
        return "generate_answer"

    @staticmethod
    def _route_after_generation(state: QAWorkflowState) -> str:
        if state.get("error"):
            return "error"
        return "build_citations"

    def _get_provider(self) -> LLMProvider:
        if self.llm_provider is None:
            self.llm_provider = self.llm_provider_factory()
        return self.llm_provider

