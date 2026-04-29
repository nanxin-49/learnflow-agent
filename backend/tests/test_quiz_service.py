import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

from app.services.quiz_service import QuizService


class FakeQuizRepository:
    def __init__(self) -> None:
        self.generated_questions = []
        self.quiz = None

    async def get_lesson_by_id(self, _session, _lesson_id):
        return SimpleNamespace(
            id=uuid4(),
            title="Agent Basics Lesson",
            content_markdown="Lesson content for quiz generation.",
            summary="Lesson summary",
            learning_path_node=SimpleNamespace(
                learning_path=SimpleNamespace(knowledge_base_id=uuid4())
            ),
        )

    async def create_quiz_with_questions(self, _session, *, lesson_id, title, questions):
        self.generated_questions = questions
        question_rows = []
        for item in questions:
            question_rows.append(
                SimpleNamespace(
                    id=uuid4(),
                    type=item["type"],
                    question=item["question"],
                    options=item["options"],
                    correct_answer=item["correct_answer"],
                    explanation=item["explanation"],
                    concepts=item["concepts"],
                )
            )
        self.quiz = SimpleNamespace(
            id=uuid4(),
            lesson_id=lesson_id,
            title=title,
            questions=question_rows,
            lesson=SimpleNamespace(
                learning_path_node=SimpleNamespace(
                    learning_path=SimpleNamespace(knowledge_base_id=uuid4())
                )
            ),
        )
        return self.quiz

    async def get_quiz_by_id(self, _session, _quiz_id):
        return self.quiz

    async def get_or_create_default_user(self, _session, *, email, name):
        _ = email
        _ = name
        return SimpleNamespace(id=uuid4())

    async def create_quiz_attempt(self, _session, *, quiz_id, user_id, answers, score, feedback):
        _ = quiz_id
        _ = user_id
        _ = answers
        _ = score
        _ = feedback
        return SimpleNamespace(id=uuid4())

    async def upsert_mastery_records(
        self,
        _session,
        *,
        user_id,
        knowledge_base_id,
        concept_scores,
        practiced_at,
        next_review_at,
    ):
        _ = user_id
        _ = knowledge_base_id
        _ = practiced_at
        _ = next_review_at
        return [
            SimpleNamespace(concept=concept, mastery_score=score)
            for concept, score in concept_scores.items()
        ]


class FakeLLMProvider:
    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        _ = user_prompt
        return json.dumps(
            {
                "title": "Generated Quiz",
                "questions": [
                    {
                        "type": "single_choice",
                        "question": "Q1",
                        "options": ["A", "B"],
                        "correct_answer": {"value": "A"},
                        "explanation": "exp1",
                        "concepts": ["c1"],
                    },
                    {
                        "type": "single_choice",
                        "question": "Q2",
                        "options": ["A", "B"],
                        "correct_answer": {"value": "B"},
                        "explanation": "exp2",
                        "concepts": ["c2"],
                    },
                    {
                        "type": "single_choice",
                        "question": "Q3",
                        "options": ["A", "B"],
                        "correct_answer": {"value": "A"},
                        "explanation": "exp3",
                        "concepts": ["c1"],
                    },
                    {
                        "type": "single_choice",
                        "question": "Q4",
                        "options": ["A", "B"],
                        "correct_answer": {"value": "B"},
                        "explanation": "exp4",
                        "concepts": ["c3"],
                    },
                    {
                        "type": "single_choice",
                        "question": "Q5",
                        "options": ["A", "B"],
                        "correct_answer": {"value": "A"},
                        "explanation": "exp5",
                        "concepts": ["c4"],
                    },
                ],
            }
        )


def test_generate_quiz_and_submit_attempt_updates_mastery() -> None:
    repository = FakeQuizRepository()
    service = QuizService(repository=repository, llm_provider=FakeLLMProvider())

    quiz = asyncio.run(service.generate_quiz(object(), lesson_id=uuid4(), question_count=5))
    assert quiz.title == "Generated Quiz"
    assert len(quiz.questions) == 5

    answers = {
        str(quiz.questions[0].id): "A",
        str(quiz.questions[1].id): "B",
        str(quiz.questions[2].id): "A",
        str(quiz.questions[3].id): "A",
        str(quiz.questions[4].id): "A",
    }
    result = asyncio.run(
        service.submit_quiz_attempt(
            object(),
            quiz_id=quiz.id,
            answers=answers,
        )
    )

    assert result["score"] == 0.8
    assert result["feedback"]["correct"] == 4
    assert len(result["updated_mastery"]) >= 1

