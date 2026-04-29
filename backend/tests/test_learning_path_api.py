from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.learning_path_service import (
    KnowledgeBaseNotFoundError,
    LearningGoalNotFoundError,
    LearningPathGenerationError,
    LearningPathNotFoundError,
    learning_path_service,
)


def test_learning_goal_create_and_generate_path_flow(monkeypatch) -> None:
    now = datetime.now(timezone.utc)
    knowledge_base_id = uuid4()
    learning_goal_id = uuid4()
    learning_path_id = uuid4()

    async def override_get_db_session():
        yield object()

    async def create_learning_goal(_session, _knowledge_base_id, payload):
        return SimpleNamespace(
            id=learning_goal_id,
            knowledge_base_id=_knowledge_base_id,
            goal_text=payload.goal_text,
            target_level=payload.target_level,
            duration_days=payload.duration_days,
            background=payload.background,
            created_at=now,
        )

    async def generate_learning_path(_session, _learning_goal_id):
        node = SimpleNamespace(
            id=uuid4(),
            learning_path_id=learning_path_id,
            title="Agent Fundamentals",
            description="Core concepts",
            order_index=1,
            difficulty="beginner",
            estimated_minutes=60,
            prerequisites=[],
            key_concepts=["agent"],
            status="pending",
            created_at=now,
            updated_at=now,
        )
        return SimpleNamespace(
            id=learning_path_id,
            knowledge_base_id=knowledge_base_id,
            learning_goal_id=_learning_goal_id,
            title="Agent Development Path",
            description="A practical roadmap",
            status="ready",
            nodes=[node],
            created_at=now,
            updated_at=now,
        )

    async def get_learning_path(_session, _learning_path_id):
        node = SimpleNamespace(
            id=uuid4(),
            learning_path_id=_learning_path_id,
            title="Agent Fundamentals",
            description="Core concepts",
            order_index=1,
            difficulty="beginner",
            estimated_minutes=60,
            prerequisites=[],
            key_concepts=["agent"],
            status="pending",
            created_at=now,
            updated_at=now,
        )
        return SimpleNamespace(
            id=_learning_path_id,
            knowledge_base_id=knowledge_base_id,
            learning_goal_id=learning_goal_id,
            title="Agent Development Path",
            description="A practical roadmap",
            status="ready",
            nodes=[node],
            created_at=now,
            updated_at=now,
        )

    monkeypatch.setattr(learning_path_service, "create_learning_goal", create_learning_goal)
    monkeypatch.setattr(learning_path_service, "generate_learning_path", generate_learning_path)
    monkeypatch.setattr(learning_path_service, "get_learning_path", get_learning_path)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            goal_resp = client.post(
                f"/api/knowledge-bases/{knowledge_base_id}/learning-goals",
                json={
                    "goal_text": "Learn Agent development in 4 weeks",
                    "target_level": "intermediate",
                    "duration_days": 28,
                    "background": "Python and FastAPI",
                },
            )
            assert goal_resp.status_code == 201
            assert goal_resp.json()["id"] == str(learning_goal_id)

            generate_resp = client.post(
                f"/api/learning-goals/{learning_goal_id}/generate-path"
            )
            assert generate_resp.status_code == 200
            body = generate_resp.json()
            assert body["learning_path_id"] == str(learning_path_id)
            assert len(body["nodes"]) == 1

            get_resp = client.get(f"/api/learning-paths/{learning_path_id}")
            assert get_resp.status_code == 200
            assert get_resp.json()["id"] == str(learning_path_id)
    finally:
        app.dependency_overrides.clear()


def test_learning_path_api_errors(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def create_learning_goal(_session, _knowledge_base_id, _payload):
        raise KnowledgeBaseNotFoundError("Knowledge base not found")

    async def generate_learning_path(_session, _learning_goal_id):
        raise LearningGoalNotFoundError("Learning goal not found")

    async def get_learning_path(_session, _learning_path_id):
        raise LearningPathNotFoundError("Learning path not found")

    monkeypatch.setattr(learning_path_service, "create_learning_goal", create_learning_goal)
    monkeypatch.setattr(learning_path_service, "generate_learning_path", generate_learning_path)
    monkeypatch.setattr(learning_path_service, "get_learning_path", get_learning_path)

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            goal_resp = client.post(
                f"/api/knowledge-bases/{uuid4()}/learning-goals",
                json={"goal_text": "x"},
            )
            assert goal_resp.status_code == 404

            generate_resp = client.post(
                f"/api/learning-goals/{uuid4()}/generate-path"
            )
            assert generate_resp.status_code == 404

            path_resp = client.get(f"/api/learning-paths/{uuid4()}")
            assert path_resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_learning_path_generate_400(monkeypatch) -> None:
    async def override_get_db_session():
        yield object()

    async def generate_learning_path(_session, _learning_goal_id):
        raise LearningPathGenerationError("Invalid learning path JSON")

    monkeypatch.setattr(learning_path_service, "generate_learning_path", generate_learning_path)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.post(f"/api/learning-goals/{uuid4()}/generate-path")
            assert response.status_code == 400
            assert response.json() == {"detail": "Invalid learning path JSON"}
    finally:
        app.dependency_overrides.clear()

