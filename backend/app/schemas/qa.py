from uuid import UUID

from pydantic import BaseModel, Field


class QARequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    knowledge_base_id: UUID | None = None
    document_id: UUID | None = None


class QASourceItem(BaseModel):
    document_id: UUID
    chunk_id: UUID
    chunk_index: int
    score: float
    title: str | None = None
    filename: str | None = None


class QARetrievedChunkItem(BaseModel):
    chunk_id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    distance: float
    metadata: dict


class QAResponse(BaseModel):
    answer: str
    sources: list[QASourceItem]
    retrieved_chunks: list[QARetrievedChunkItem]
