from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.database import Report
from models.schemas import ReportGenerateRequest
from services.report_service import report_service

router = APIRouter(prefix="/api/tasks/{task_id}/reports", tags=["reports"])


def serialize_report(report: Report, include_body: bool = True) -> dict:
    data = {
        "id": str(report.id),
        "task_id": str(report.task_id),
        "report_type": report.report_type,
        "title": report.title,
        "status": report.status,
        "created_at": report.created_at,
        "updated_at": report.updated_at,
    }
    if include_body:
        data.update(
            {
                "structured_json": report.structured_json or {},
                "markdown": report.markdown,
                "citations_json": report.citations_json or [],
            }
        )
    return data


@router.post("/generate")
async def generate_report(
    task_id: str,
    data: ReportGenerateRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        report = await report_service.generate_report(
            session=session,
            task_id=task_id,
            report_type=data.report_type,
            api_key=data.api_key,
            model=data.model,
            base_url=data.base_url,
        )
        return serialize_report(report)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"Report generation failed: {exc}")


@router.get("")
async def list_reports(task_id: str, session: AsyncSession = Depends(get_session)):
    reports = await report_service.list_reports(session, task_id)
    return [serialize_report(report, include_body=False) for report in reports]


@router.get("/{report_id}")
async def get_report(
    task_id: str, report_id: str, session: AsyncSession = Depends(get_session)
):
    report = await report_service.get_report(session, task_id, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")
    return serialize_report(report)
