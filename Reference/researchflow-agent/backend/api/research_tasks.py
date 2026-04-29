from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.database import Report, ResearchTask
from models.schemas import ResearchTaskCreate, ResearchTaskUpdate
from services.research_task_service import research_task_service

router = APIRouter(prefix="/api/tasks", tags=["research-tasks"])


def serialize_report_summary(report: Report | None) -> dict | None:
    if report is None:
        return None
    return {
        "id": str(report.id),
        "task_id": str(report.task_id),
        "report_type": report.report_type,
        "title": report.title,
        "status": report.status,
        "created_at": report.created_at,
        "updated_at": report.updated_at,
    }


def serialize_task(task: ResearchTask) -> dict:
    loaded_reports = task.__dict__.get("reports") or []
    loaded_sources = task.__dict__.get("sources") or []
    reports = sorted(loaded_reports, key=lambda item: item.created_at, reverse=True)
    sources = loaded_sources
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "task_type": task.task_type,
        "constraints": task.constraints,
        "status": task.status,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "sources_count": len(sources),
        "selected_sources_count": len([source for source in sources if source.selected]),
        "reports_count": len(reports),
        "latest_report": serialize_report_summary(reports[0] if reports else None),
    }


@router.post("")
async def create_task(
    data: ResearchTaskCreate, session: AsyncSession = Depends(get_session)
):
    task = await research_task_service.create_task(session, data)
    return serialize_task(task)


@router.get("")
async def list_tasks(limit: int = 50, session: AsyncSession = Depends(get_session)):
    tasks = await research_task_service.list_tasks(session, limit)
    return [serialize_task(task) for task in tasks]


@router.get("/{task_id}")
async def get_task(task_id: str, session: AsyncSession = Depends(get_session)):
    task = await research_task_service.get_task(session, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    return serialize_task(task)


@router.patch("/{task_id}")
async def update_task(
    task_id: str,
    data: ResearchTaskUpdate,
    session: AsyncSession = Depends(get_session),
):
    task = await research_task_service.update_task(session, task_id, data)
    if task is None:
        raise HTTPException(404, "Task not found")
    return serialize_task(task)


@router.delete("/{task_id}")
async def delete_task(task_id: str, session: AsyncSession = Depends(get_session)):
    deleted = await research_task_service.delete_task(session, task_id)
    if not deleted:
        raise HTTPException(404, "Task not found")
    return {"success": True}
