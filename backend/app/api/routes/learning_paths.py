from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.learning import (
    LearningGoalCreate,
    LearningGoalResponse,
    LearningPathGenerateResponse,
    LearningPathNodeResponse,
    LearningPathResponse,
)
from app.services.learning_path_service import (
    KnowledgeBaseNotFoundError,
    LearningGoalNotFoundError,
    LearningPathGenerationError,
    LearningPathNotFoundError,
    learning_path_service,
)

router = APIRouter(tags=["learning"])


def _to_learning_path_response(learning_path) -> LearningPathResponse:
    ordered_nodes = sorted(learning_path.nodes, key=lambda item: item.order_index)
    return LearningPathResponse(
        id=learning_path.id,
        knowledge_base_id=learning_path.knowledge_base_id,
        learning_goal_id=learning_path.learning_goal_id,
        title=learning_path.title,
        description=learning_path.description,
        status=learning_path.status,
        created_at=learning_path.created_at,
        updated_at=learning_path.updated_at,
        nodes=[
            LearningPathNodeResponse(
                id=node.id,
                learning_path_id=node.learning_path_id,
                title=node.title,
                description=node.description,
                order_index=node.order_index,
                difficulty=node.difficulty,
                estimated_minutes=node.estimated_minutes,
                prerequisites=node.prerequisites,
                key_concepts=node.key_concepts,
                status=node.status,
                created_at=node.created_at,
                updated_at=node.updated_at,
            )
            for node in ordered_nodes
        ],
    )


@router.post(
    "/api/knowledge-bases/{knowledge_base_id}/learning-goals",
    response_model=LearningGoalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_learning_goal(
    knowledge_base_id: UUID,
    payload: LearningGoalCreate,
    session: AsyncSession = Depends(get_db_session),
) -> LearningGoalResponse:
    try:
        learning_goal = await learning_path_service.create_learning_goal(
            session, knowledge_base_id, payload
        )
    except KnowledgeBaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return LearningGoalResponse(
        id=learning_goal.id,
        knowledge_base_id=learning_goal.knowledge_base_id,
        goal_text=learning_goal.goal_text,
        target_level=learning_goal.target_level,
        duration_days=learning_goal.duration_days,
        background=learning_goal.background,
        created_at=learning_goal.created_at,
    )


@router.post(
    "/api/learning-goals/{learning_goal_id}/generate-path",
    response_model=LearningPathGenerateResponse,
)
async def generate_learning_path(
    learning_goal_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> LearningPathGenerateResponse:
    try:
        learning_path = await learning_path_service.generate_learning_path(
            session, learning_goal_id
        )
    except LearningGoalNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except LearningPathGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    result = _to_learning_path_response(learning_path)
    return LearningPathGenerateResponse(
        learning_path_id=result.id,
        title=result.title,
        description=result.description,
        status=result.status,
        nodes=result.nodes,
    )


@router.get(
    "/api/learning-paths/{learning_path_id}",
    response_model=LearningPathResponse,
)
async def get_learning_path(
    learning_path_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> LearningPathResponse:
    try:
        learning_path = await learning_path_service.get_learning_path(
            session, learning_path_id
        )
    except LearningPathNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _to_learning_path_response(learning_path)

