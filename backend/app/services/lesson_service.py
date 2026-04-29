import json
from collections.abc import Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.learning_repository import LearningRepository
from app.services.lesson_prompt_builder import LESSON_SYSTEM_PROMPT, build_lesson_user_prompt
from app.services.llm_provider import (
    LLMProvider,
    LLMProviderConfigError,
    LLMProviderError,
    build_llm_provider,
)
from app.services.retrieval_service import (
    RetrievalError,
    RetrievalService,
    retrieval_service,
)


class LearningPathNodeNotFoundError(Exception):
    pass


class LessonNotFoundError(Exception):
    pass


class LessonGenerationError(Exception):
    pass


class LessonService:
    def __init__(
        self,
        *,
        learning_repository: LearningRepository | None = None,
        retrieval: RetrievalService | None = None,
        llm_provider: LLMProvider | None = None,
        llm_provider_factory: Callable[[], LLMProvider] | None = None,
    ) -> None:
        self.learning_repository = learning_repository or LearningRepository()
        self.retrieval = retrieval or retrieval_service
        self.llm_provider = llm_provider
        self.llm_provider_factory = llm_provider_factory or build_llm_provider

    async def generate_lesson(
        self,
        session: AsyncSession,
        *,
        learning_path_node_id: UUID,
        top_k: int = 5,
    ):
        node = await self.learning_repository.get_learning_path_node_by_id(
            session, learning_path_node_id
        )
        if node is None:
            raise LearningPathNodeNotFoundError("Learning path node not found")

        knowledge_base_id = getattr(node.learning_path, "knowledge_base_id", None)
        retrieval_query = self._build_retrieval_query(node)
        try:
            retrieved_chunks = await self.retrieval.search_chunks(
                session,
                query=retrieval_query,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                document_id=None,
            )
        except RetrievalError as exc:
            raise LessonGenerationError(str(exc)) from exc

        if not retrieved_chunks:
            lesson_payload = {
                "title": f"{node.title} (Context Limited)",
                "content_markdown": (
                    "Not enough indexed context was retrieved to generate a detailed lesson. "
                    "Please upload more relevant materials and retry."
                ),
                "summary": "Insufficient retrieved context for lesson generation.",
                "examples": [],
            }
        else:
            prompt = build_lesson_user_prompt(
                node_title=node.title,
                node_description=node.description,
                key_concepts=node.key_concepts or [],
                retrieved_chunks=retrieved_chunks,
            )
            try:
                provider = self._get_provider()
                raw_output = await provider.generate(
                    system_prompt=LESSON_SYSTEM_PROMPT,
                    user_prompt=prompt,
                )
                lesson_payload = self._parse_lesson_json(raw_output)
            except (LLMProviderConfigError, LLMProviderError, ValueError) as exc:
                raise LessonGenerationError(str(exc)) from exc

        citations = self._build_citations(retrieved_chunks)
        lesson = await self.learning_repository.create_lesson(
            session,
            learning_path_node_id=learning_path_node_id,
            title=str(lesson_payload.get("title") or node.title),
            content_markdown=str(lesson_payload.get("content_markdown") or ""),
            summary=self._optional_text(lesson_payload.get("summary")),
            examples=self._normalize_examples(lesson_payload.get("examples")),
            citations=citations,
        )
        return lesson

    async def get_lesson(self, session: AsyncSession, lesson_id: UUID):
        lesson = await self.learning_repository.get_lesson_by_id(session, lesson_id)
        if lesson is None:
            raise LessonNotFoundError("Lesson not found")
        return lesson

    @staticmethod
    def _build_retrieval_query(node) -> str:
        concepts = ", ".join([str(item) for item in (node.key_concepts or [])])
        parts = [node.title, node.description or "", concepts]
        return " | ".join([item.strip() for item in parts if str(item).strip()])

    @staticmethod
    def _build_citations(retrieved_chunks: list) -> list[dict]:
        citations = []
        for chunk in retrieved_chunks:
            citations.append(
                {
                    "document_id": str(chunk.document_id),
                    "chunk_id": str(chunk.chunk_id),
                    "chunk_index": chunk.chunk_index,
                    "score": max(0.0, 1.0 - float(chunk.distance)),
                }
            )
        return citations

    @staticmethod
    def _optional_text(value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _normalize_examples(value) -> list:
        if isinstance(value, list):
            return [str(item) for item in value]
        if value is None:
            return []
        return [str(value)]

    @staticmethod
    def _parse_lesson_json(raw_output: str) -> dict:
        text = raw_output.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Lesson response must be a JSON object.")
        if "content_markdown" not in parsed:
            raise ValueError("Lesson response missing content_markdown.")
        return parsed

    def _get_provider(self) -> LLMProvider:
        if self.llm_provider is None:
            self.llm_provider = self.llm_provider_factory()
        return self.llm_provider


lesson_service = LessonService()
