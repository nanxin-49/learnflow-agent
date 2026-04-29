from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.knowledge_base import (
    DeleteResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
)
from app.services.knowledge_base_service import knowledge_base_service

router = APIRouter(prefix="/api/knowledge-bases", tags=["knowledge-bases"])


@router.post(
    "",
    response_model=KnowledgeBaseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_knowledge_base(
    payload: KnowledgeBaseCreate,
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeBaseResponse:
    knowledge_base = await knowledge_base_service.create_knowledge_base(session, payload)
    return KnowledgeBaseResponse.model_validate(knowledge_base)


@router.get("", response_model=list[KnowledgeBaseResponse])
async def list_knowledge_bases(
    session: AsyncSession = Depends(get_db_session),
) -> list[KnowledgeBaseResponse]:
    knowledge_bases = await knowledge_base_service.list_knowledge_bases(session)
    return [KnowledgeBaseResponse.model_validate(item) for item in knowledge_bases]


@router.get("/{knowledge_base_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    knowledge_base_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeBaseResponse:
    knowledge_base = await knowledge_base_service.get_knowledge_base(
        session, knowledge_base_id
    )
    if knowledge_base is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )
    return KnowledgeBaseResponse.model_validate(knowledge_base)


@router.patch("/{knowledge_base_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    knowledge_base_id: UUID,
    payload: KnowledgeBaseUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeBaseResponse:
    knowledge_base = await knowledge_base_service.update_knowledge_base(
        session, knowledge_base_id, payload
    )
    if knowledge_base is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )
    return KnowledgeBaseResponse.model_validate(knowledge_base)


@router.delete("/{knowledge_base_id}", response_model=DeleteResponse)
async def delete_knowledge_base(
    knowledge_base_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> DeleteResponse:
    deleted = await knowledge_base_service.delete_knowledge_base(session, knowledge_base_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )
    return DeleteResponse(success=True)

