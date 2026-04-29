from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.quiz_service import (
    LessonNotFoundError,
    QuizEvaluationError,
    QuizGenerationError,
    QuizNotFoundError,
    quiz_service,
)


def test_generate_quiz_and_submit_attempt_api(monkeypatch) -> None:
    quiz_id = uuid4()
    question_id = uuid4()
    attempt_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def generate_quiz(_session, *, lesson_id, question_count):
        _ = lesson_id
        _ = question_count
        return SimpleNamespace(
            id=quiz_id,
            title="Agent Quiz",
            questions=[
                SimpleNamespace(
                    id=question_id,
                    type="single_choice",
                    question="Q1",
                    options=["A", "B"],
                    concepts=["agent"],
                )
            ],
        )

    async def submit_quiz_attempt(_session, *, quiz_id, answers):
        _ = quiz_id
        _ = answers
        return {
            "attempt_id": attempt_id,
            "score": 1.0,
            "feedback": {"summary": "all correct"},
            "updated_mastery": [{"concept": "agent", "mastery_score": 1.0}],
        }

    monkeypatch.setattr(quiz_service, "generate_quiz", generate_quiz)
    monkeypatch.setattr(quiz_service, "submit_quiz_attempt", submit_quiz_attempt)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            gen = client.post(f"/api/lessons/{uuid4()}/generate-quiz")
            assert gen.status_code == 200
            assert gen.json()["quiz_id"] == str(quiz_id)

            attempt = client.post(
                f"/api/quizzes/{quiz_id}/attempts",
                json={"answers": {str(question_id): "A"}},
            )
            assert attempt.status_code == 200
            assert attempt.json()["attempt_id"] == str(attempt_id)
            assert attempt.json()["score"] == 1.0
    finally:
        app.dependency_overrides.clear()


def test_quiz_api_errors(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def generate_not_found(_session, *, lesson_id, question_count):
        _ = lesson_id
        _ = question_count
        raise LessonNotFoundError("Lesson not found")

    async def generate_failed(_session, *, lesson_id, question_count):
        _ = lesson_id
        _ = question_count
        raise QuizGenerationError("Quiz generation failed")

    async def attempt_not_found(_session, *, quiz_id, answers):
        _ = quiz_id
        _ = answers
        raise QuizNotFoundError("Quiz not found")

    async def attempt_failed(_session, *, quiz_id, answers):
        _ = quiz_id
        _ = answers
        raise QuizEvaluationError("Quiz evaluation failed")

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        monkeypatch.setattr(quiz_service, "generate_quiz", generate_not_found)
        with TestClient(app) as client:
            resp = client.post(f"/api/lessons/{uuid4()}/generate-quiz")
            assert resp.status_code == 404
            assert resp.json() == {"detail": "Lesson not found"}

        monkeypatch.setattr(quiz_service, "generate_quiz", generate_failed)
        with TestClient(app) as client:
            resp = client.post(f"/api/lessons/{uuid4()}/generate-quiz")
            assert resp.status_code == 400
            assert resp.json() == {"detail": "Quiz generation failed"}

        monkeypatch.setattr(quiz_service, "submit_quiz_attempt", attempt_not_found)
        with TestClient(app) as client:
            resp = client.post(f"/api/quizzes/{uuid4()}/attempts", json={"answers": {}})
            assert resp.status_code == 404
            assert resp.json() == {"detail": "Quiz not found"}

        monkeypatch.setattr(quiz_service, "submit_quiz_attempt", attempt_failed)
        with TestClient(app) as client:
            resp = client.post(f"/api/quizzes/{uuid4()}/attempts", json={"answers": {}})
            assert resp.status_code == 400
            assert resp.json() == {"detail": "Quiz evaluation failed"}
    finally:
        app.dependency_overrides.clear()

