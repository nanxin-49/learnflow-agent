from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.database import FollowupMessage
from models.schemas import FollowupCreate
from services.followup_service import followup_service

router = APIRouter(prefix="/api/tasks/{task_id}/followups", tags=["followups"])


def serialize_message(message: FollowupMessage) -> dict:
    return {
        "id": str(message.id),
        "task_id": str(message.task_id),
        "report_id": str(message.report_id) if message.report_id else None,
        "role": message.role,
        "content": message.content,
        "citations_json": message.citations_json or [],
        "created_at": message.created_at,
    }


@router.get("")
async def list_followups(task_id: str, session: AsyncSession = Depends(get_session)):
    messages = await followup_service.list_messages(session, task_id)
    return [serialize_message(message) for message in messages]


@router.post("")
async def create_followup(
    task_id: str,
    data: FollowupCreate,
    session: AsyncSession = Depends(get_session),
):
    try:
        message = await followup_service.create_followup(
            session=session,
            task_id=task_id,
            message=data.message,
            report_id=data.report_id,
            api_key=data.api_key,
            model=data.model,
            base_url=data.base_url,
        )
        return serialize_message(message)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"Follow-up failed: {exc}")
