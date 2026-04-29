from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.lesson import LessonGenerateResponse, LessonResponse
from app.services.lesson_service import (
    LearningPathNodeNotFoundError,
    LessonGenerationError,
    LessonNotFoundError,
    lesson_service,
)

router = APIRouter(tags=["lessons"])


def _to_lesson_generate_response(lesson) -> LessonGenerateResponse:
    return LessonGenerateResponse(
        lesson_id=lesson.id,
        title=lesson.title,
        content_markdown=lesson.content_markdown,
        summary=lesson.summary,
        examples=lesson.examples or [],
        citations=lesson.citations or [],
    )


def _to_lesson_response(lesson) -> LessonResponse:
    return LessonResponse(
        id=lesson.id,
        learning_path_node_id=lesson.learning_path_node_id,
        title=lesson.title,
        content_markdown=lesson.content_markdown,
        summary=lesson.summary,
        examples=lesson.examples or [],
        citations=lesson.citations or [],
        created_at=lesson.created_at,
        updated_at=lesson.updated_at,
    )


@router.post(
    "/api/learning-path-nodes/{learning_path_node_id}/generate-lesson",
    response_model=LessonGenerateResponse,
)
async def generate_lesson(
    learning_path_node_id: UUID,
    top_k: int = 5,
    session: AsyncSession = Depends(get_db_session),
) -> LessonGenerateResponse:
    try:
        lesson = await lesson_service.generate_lesson(
            session,
            learning_path_node_id=learning_path_node_id,
            top_k=top_k,
        )
    except LearningPathNodeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except LessonGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _to_lesson_generate_response(lesson)


@router.get("/api/lessons/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> LessonResponse:
    try:
        lesson = await lesson_service.get_lesson(session, lesson_id)
    except LessonNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _to_lesson_response(lesson)

