from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.qa import QARequest, QAResponse
from app.services.rag_service import RAGServiceError, rag_service

router = APIRouter(tags=["qa"])


@router.post("/api/qa", response_model=QAResponse)
async def qa(
    payload: QARequest,
    session: AsyncSession = Depends(get_db_session),
) -> QAResponse:
    try:
        result = await rag_service.ask(
            session,
            question=payload.question,
            top_k=payload.top_k,
            knowledge_base_id=payload.knowledge_base_id,
            document_id=payload.document_id,
        )
    except RAGServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return QAResponse(**result)
