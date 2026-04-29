from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class LessonCitationItem(BaseModel):
    document_id: UUID
    chunk_id: UUID
    chunk_index: int
    score: float


class LessonGenerateResponse(BaseModel):
    lesson_id: UUID
    title: str
    content_markdown: str
    summary: str | None = None
    examples: list
    citations: list[LessonCitationItem]


class LessonResponse(BaseModel):
    id: UUID
    learning_path_node_id: UUID
    title: str
    content_markdown: str
    summary: str | None = None
    examples: list
    citations: list[LessonCitationItem]
    created_at: datetime
    updated_at: datetime

