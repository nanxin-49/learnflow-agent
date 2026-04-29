from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DocumentMetadataResponse(BaseModel):
    document_id: UUID
    filename: str
    status: str
    size: int
    content_type: str | None
    created_at: datetime


class DocumentStatusResponse(BaseModel):
    document_id: UUID
    status: str


class DocumentProcessResponse(BaseModel):
    document_id: UUID
    status: str
    chunk_count: int
    error_message: str | None = None


class DocumentChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    char_count: int
    metadata: dict
    created_at: datetime


class DocumentEmbedResponse(BaseModel):
    document_id: UUID
    status: str
    total_chunks: int
    embedded_chunk_count: int
    skipped_chunk_count: int
    error_message: str | None = None
