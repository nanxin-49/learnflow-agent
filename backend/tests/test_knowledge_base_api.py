from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db_session
from app.main import app
from app.services.knowledge_base_service import knowledge_base_service


def test_knowledge_base_crud_flow(monkeypatch) -> None:
    store: dict[UUID, SimpleNamespace] = {}
    now = datetime.now(timezone.utc)

    async def override_get_db_session():
        yield object()

    async def create_knowledge_base(_session, data):
        kb = SimpleNamespace(
            id=uuid4(),
            name=data.name,
            description=data.description,
            topic=data.topic,
            created_at=now,
            updated_at=now,
        )
        store[kb.id] = kb
        return kb

    async def list_knowledge_bases(_session):
        return list(store.values())

    async def get_knowledge_base(_session, knowledge_base_id):
        return store.get(knowledge_base_id)

    async def update_knowledge_base(_session, knowledge_base_id, data):
        kb = store.get(knowledge_base_id)
        if kb is None:
            return None
        updates = data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(kb, field, value)
        kb.updated_at = datetime.now(timezone.utc)
        return kb

    async def delete_knowledge_base(_session, knowledge_base_id):
        return store.pop(knowledge_base_id, None) is not None

    monkeypatch.setattr(
        knowledge_base_service, "create_knowledge_base", create_knowledge_base
    )
    monkeypatch.setattr(
        knowledge_base_service, "list_knowledge_bases", list_knowledge_bases
    )
    monkeypatch.setattr(knowledge_base_service, "get_knowledge_base", get_knowledge_base)
    monkeypatch.setattr(
        knowledge_base_service, "update_knowledge_base", update_knowledge_base
    )
    monkeypatch.setattr(
        knowledge_base_service, "delete_knowledge_base", delete_knowledge_base
    )

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            create_resp = client.post(
                "/api/knowledge-bases",
                json={
                    "name": "Agent Development",
                    "description": "Learn agent engineering",
                    "topic": "AI Agents",
                },
            )
            assert create_resp.status_code == 201
            created = create_resp.json()
            kb_id = created["id"]
            assert created["name"] == "Agent Development"

            list_resp = client.get("/api/knowledge-bases")
            assert list_resp.status_code == 200
            listed = list_resp.json()
            assert len(listed) == 1
            assert listed[0]["id"] == kb_id

            get_resp = client.get(f"/api/knowledge-bases/{kb_id}")
            assert get_resp.status_code == 200
            assert get_resp.json()["name"] == "Agent Development"

            patch_resp = client.patch(
                f"/api/knowledge-bases/{kb_id}",
                json={
                    "name": "Updated Knowledge Base",
                    "description": "Updated description",
                    "topic": "RAG",
                },
            )
            assert patch_resp.status_code == 200
            patched = patch_resp.json()
            assert patched["name"] == "Updated Knowledge Base"
            assert patched["topic"] == "RAG"

            not_found_before_delete = client.get(f"/api/knowledge-bases/{uuid4()}")
            assert not_found_before_delete.status_code == 404
            assert not_found_before_delete.json()["detail"] == "Knowledge base not found"

            delete_resp = client.delete(f"/api/knowledge-bases/{kb_id}")
            assert delete_resp.status_code == 200
            assert delete_resp.json() == {"success": True}

            get_after_delete = client.get(f"/api/knowledge-bases/{kb_id}")
            assert get_after_delete.status_code == 404
            assert get_after_delete.json()["detail"] == "Knowledge base not found"
    finally:
        app.dependency_overrides.clear()

