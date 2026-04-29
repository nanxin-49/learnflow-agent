from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.lesson_service import (
    LearningPathNodeNotFoundError,
    LessonGenerationError,
    LessonNotFoundError,
    lesson_service,
)


def test_generate_lesson_and_get_lesson_api(monkeypatch) -> None:
    now = datetime.now(timezone.utc)
    lesson_id = uuid4()
    node_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def generate_lesson(_session, *, learning_path_node_id, top_k):
        _ = top_k
        return SimpleNamespace(
            id=lesson_id,
            learning_path_node_id=learning_path_node_id,
            title="Agent Basics",
            content_markdown="Lesson content [chunk:123]",
            summary="Lesson summary",
            examples=["Example 1"],
            citations=[
                {
                    "document_id": uuid4(),
                    "chunk_id": uuid4(),
                    "chunk_index": 0,
                    "score": 0.91,
                }
            ],
            created_at=now,
            updated_at=now,
        )

    async def get_lesson(_session, _lesson_id):
        return SimpleNamespace(
            id=_lesson_id,
            learning_path_node_id=node_id,
            title="Agent Basics",
            content_markdown="Lesson content [chunk:123]",
            summary="Lesson summary",
            examples=["Example 1"],
            citations=[
                {
                    "document_id": uuid4(),
                    "chunk_id": uuid4(),
                    "chunk_index": 0,
                    "score": 0.91,
                }
            ],
            created_at=now,
            updated_at=now,
        )

    monkeypatch.setattr(lesson_service, "generate_lesson", generate_lesson)
    monkeypatch.setattr(lesson_service, "get_lesson", get_lesson)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            gen = client.post(f"/api/learning-path-nodes/{node_id}/generate-lesson")
            assert gen.status_code == 200
            body = gen.json()
            assert body["lesson_id"] == str(lesson_id)
            assert "citations" in body

            get = client.get(f"/api/lessons/{lesson_id}")
            assert get.status_code == 200
            assert get.json()["id"] == str(lesson_id)
    finally:
        app.dependency_overrides.clear()


def test_lesson_api_error_cases(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def generate_not_found(_session, *, learning_path_node_id, top_k):
        _ = learning_path_node_id
        _ = top_k
        raise LearningPathNodeNotFoundError("Learning path node not found")

    async def generate_failed(_session, *, learning_path_node_id, top_k):
        _ = learning_path_node_id
        _ = top_k
        raise LessonGenerationError("Lesson generation failed")

    async def get_not_found(_session, _lesson_id):
        _ = _lesson_id
        raise LessonNotFoundError("Lesson not found")

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        monkeypatch.setattr(lesson_service, "generate_lesson", generate_not_found)
        with TestClient(app) as client:
            resp = client.post(f"/api/learning-path-nodes/{uuid4()}/generate-lesson")
            assert resp.status_code == 404
            assert resp.json() == {"detail": "Learning path node not found"}

        monkeypatch.setattr(lesson_service, "generate_lesson", generate_failed)
        with TestClient(app) as client:
            resp = client.post(f"/api/learning-path-nodes/{uuid4()}/generate-lesson")
            assert resp.status_code == 400
            assert resp.json() == {"detail": "Lesson generation failed"}

        monkeypatch.setattr(lesson_service, "get_lesson", get_not_found)
        with TestClient(app) as client:
            resp = client.get(f"/api/lessons/{uuid4()}")
            assert resp.status_code == 404
            assert resp.json() == {"detail": "Lesson not found"}
    finally:
        app.dependency_overrides.clear()

