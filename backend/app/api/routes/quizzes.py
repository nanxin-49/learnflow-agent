from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.quiz import (
    QuizAttemptCreate,
    QuizAttemptResponse,
    QuizGenerateResponse,
    QuizQuestionResponse,
)
from app.services.quiz_service import (
    LessonNotFoundError,
    QuizEvaluationError,
    QuizGenerationError,
    QuizNotFoundError,
    quiz_service,
)

router = APIRouter(tags=["quizzes"])


@router.post(
    "/api/lessons/{lesson_id}/generate-quiz",
    response_model=QuizGenerateResponse,
)
async def generate_quiz(
    lesson_id: UUID,
    question_count: int = 5,
    session: AsyncSession = Depends(get_db_session),
) -> QuizGenerateResponse:
    try:
        quiz = await quiz_service.generate_quiz(
            session,
            lesson_id=lesson_id,
            question_count=question_count,
        )
    except LessonNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except QuizGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return QuizGenerateResponse(
        quiz_id=quiz.id,
        title=quiz.title,
        questions=[
            QuizQuestionResponse(
                id=question.id,
                type=question.type,
                question=question.question,
                options=question.options or [],
                concepts=question.concepts or [],
            )
            for question in (quiz.questions or [])
        ],
    )


@router.post(
    "/api/quizzes/{quiz_id}/attempts",
    response_model=QuizAttemptResponse,
)
async def submit_quiz_attempt(
    quiz_id: UUID,
    payload: QuizAttemptCreate,
    session: AsyncSession = Depends(get_db_session),
) -> QuizAttemptResponse:
    try:
        result = await quiz_service.submit_quiz_attempt(
            session,
            quiz_id=quiz_id,
            answers=payload.answers,
        )
    except QuizNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except QuizEvaluationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return QuizAttemptResponse(**result)

