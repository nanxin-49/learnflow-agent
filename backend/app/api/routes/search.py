from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.search import (
    VectorSearchRequest,
    VectorSearchResponse,
    VectorSearchResultItem,
)
from app.services.retrieval_service import RetrievalError, retrieval_service

router = APIRouter(tags=["search"])


@router.post("/api/search", response_model=VectorSearchResponse)
async def search_chunks(
    payload: VectorSearchRequest,
    session: AsyncSession = Depends(get_db_session),
) -> VectorSearchResponse:
    try:
        results = await retrieval_service.search_chunks(
            session,
            query=payload.query,
            top_k=payload.top_k,
            knowledge_base_id=payload.knowledge_base_id,
            document_id=payload.document_id,
        )
    except RetrievalError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return VectorSearchResponse(
        results=[
            VectorSearchResultItem(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                chunk_index=item.chunk_index,
                content=item.content,
                distance=item.distance,
                metadata=item.metadata,
            )
            for item in results
        ]
    )
