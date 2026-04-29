from uuid import UUID

from pydantic import BaseModel, Field


class VectorSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    knowledge_base_id: UUID | None = None
    document_id: UUID | None = None


class VectorSearchResultItem(BaseModel):
    chunk_id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    distance: float
    metadata: dict


class VectorSearchResponse(BaseModel):
    results: list[VectorSearchResultItem]
