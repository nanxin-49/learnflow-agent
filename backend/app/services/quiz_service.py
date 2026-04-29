import json
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import DefaultDict
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.quiz_repository import QuizRepository
from app.services.llm_provider import (
    LLMProvider,
    LLMProviderConfigError,
    LLMProviderError,
    build_llm_provider,
)
from app.services.quiz_prompt_builder import QUIZ_SYSTEM_PROMPT, build_quiz_user_prompt


class LessonNotFoundError(Exception):
    pass


class QuizNotFoundError(Exception):
    pass


class QuizGenerationError(Exception):
    pass


class QuizEvaluationError(Exception):
    pass


class QuizService:
    def __init__(
        self,
        *,
        repository: QuizRepository | None = None,
        llm_provider: LLMProvider | None = None,
        llm_provider_factory: Callable[[], LLMProvider] | None = None,
    ) -> None:
        self.repository = repository or QuizRepository()
        self.llm_provider = llm_provider
        self.llm_provider_factory = llm_provider_factory or build_llm_provider

    async def generate_quiz(
        self,
        session: AsyncSession,
        *,
        lesson_id: UUID,
        question_count: int = 5,
    ):
        lesson = await self.repository.get_lesson_by_id(session, lesson_id)
        if lesson is None:
            raise LessonNotFoundError("Lesson not found")
        if question_count <= 0:
            raise QuizGenerationError("question_count must be greater than 0.")

        prompt = build_quiz_user_prompt(
            lesson_title=lesson.title,
            content_markdown=lesson.content_markdown,
            summary=lesson.summary,
            question_count=question_count,
        )

        try:
            provider = self._get_provider()
            raw_output = await provider.generate(
                system_prompt=QUIZ_SYSTEM_PROMPT,
                user_prompt=prompt,
            )
            parsed = self._parse_quiz_json(raw_output, question_count)
        except (LLMProviderConfigError, LLMProviderError, ValueError) as exc:
            raise QuizGenerationError(str(exc)) from exc

        return await self.repository.create_quiz_with_questions(
            session,
            lesson_id=lesson_id,
            title=parsed.get("title") or f"{lesson.title} Quiz",
            questions=parsed["questions"],
        )

    async def submit_quiz_attempt(
        self,
        session: AsyncSession,
        *,
        quiz_id: UUID,
        answers: dict,
    ) -> dict:
        quiz = await self.repository.get_quiz_by_id(session, quiz_id)
        if quiz is None:
            raise QuizNotFoundError("Quiz not found")
        questions = list(quiz.questions or [])
        if not questions:
            raise QuizEvaluationError("Quiz has no questions to evaluate.")

        user = await self.repository.get_or_create_default_user(
            session,
            email=settings.default_user_email,
            name=settings.default_user_name,
        )

        evaluation = self._evaluate_answers(questions, answers)
        score = evaluation["score"]

        attempt = await self.repository.create_quiz_attempt(
            session,
            quiz_id=quiz.id,
            user_id=user.id,
            answers=answers,
            score=score,
            feedback=evaluation["feedback"],
        )

        knowledge_base_id = quiz.lesson.learning_path_node.learning_path.knowledge_base_id
        concept_scores = self._compute_concept_scores(evaluation["items"])
        now = datetime.now(timezone.utc)
        next_review = now + timedelta(days=7 if score >= 0.8 else 3)
        mastery_rows = await self.repository.upsert_mastery_records(
            session,
            user_id=user.id,
            knowledge_base_id=knowledge_base_id,
            concept_scores=concept_scores,
            practiced_at=now,
            next_review_at=next_review,
        )

        return {
            "attempt_id": attempt.id,
            "score": score,
            "feedback": evaluation["feedback"],
            "updated_mastery": [
                {"concept": row.concept, "mastery_score": row.mastery_score}
                for row in mastery_rows
            ],
        }

    @staticmethod
    def _parse_quiz_json(raw_output: str, question_count: int) -> dict:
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
            raise ValueError("Quiz response must be a JSON object.")
        questions = parsed.get("questions")
        if not isinstance(questions, list) or not questions:
            raise ValueError("Quiz response missing questions list.")
        if len(questions) != question_count:
            raise ValueError(
                f"Quiz response returned {len(questions)} questions, expected {question_count}."
            )

        normalized_questions = []
        for item in questions:
            if not isinstance(item, dict):
                raise ValueError("Each quiz question must be a JSON object.")
            question_text = str(item.get("question") or "").strip()
            if not question_text:
                raise ValueError("Quiz question text cannot be empty.")
            normalized_questions.append(
                {
                    "type": str(item.get("type") or "single_choice"),
                    "question": question_text,
                    "options": item.get("options", []),
                    "correct_answer": item.get("correct_answer", {}),
                    "explanation": item.get("explanation"),
                    "concepts": item.get("concepts", []),
                }
            )
        parsed["questions"] = normalized_questions
        return parsed

    @staticmethod
    def _normalize_value(value):
        if isinstance(value, (dict, list)):
            return json.dumps(value, sort_keys=True, ensure_ascii=False)
        if value is None:
            return ""
        return str(value).strip().lower()

    def _evaluate_answers(self, questions: list, answers: dict) -> dict:
        items = []
        correct_count = 0

        for question in questions:
            answer_key = str(question.id)
            user_answer = answers.get(answer_key)
            expected_container = question.correct_answer or {}
            expected = expected_container.get("value") if isinstance(expected_container, dict) else expected_container
            is_correct = self._normalize_value(user_answer) == self._normalize_value(expected)
            if is_correct:
                correct_count += 1
            items.append(
                {
                    "question_id": answer_key,
                    "is_correct": is_correct,
                    "expected": expected,
                    "provided": user_answer,
                    "explanation": question.explanation,
                    "concepts": question.concepts or [],
                }
            )

        score = round(correct_count / len(questions), 4)
        feedback = {
            "correct": correct_count,
            "total": len(questions),
            "summary": f"You answered {correct_count}/{len(questions)} correctly.",
            "items": items,
        }
        return {"score": score, "feedback": feedback, "items": items}

    @staticmethod
    def _compute_concept_scores(items: list[dict]) -> dict[str, float]:
        stats: DefaultDict[str, dict[str, int]] = defaultdict(
            lambda: {"correct": 0, "total": 0}
        )
        for item in items:
            concepts = item.get("concepts") or []
            for concept in concepts:
                concept_name = str(concept).strip()
                if not concept_name:
                    continue
                stats[concept_name]["total"] += 1
                if item.get("is_correct"):
                    stats[concept_name]["correct"] += 1
        return {
            concept: round(values["correct"] / values["total"], 4)
            for concept, values in stats.items()
            if values["total"] > 0
        }

    def _get_provider(self) -> LLMProvider:
        if self.llm_provider is None:
            self.llm_provider = self.llm_provider_factory()
        return self.llm_provider


quiz_service = QuizService()
