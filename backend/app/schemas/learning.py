from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LearningGoalCreate(BaseModel):
    goal_text: str = Field(min_length=1)
    target_level: str | None = None
    duration_days: int | None = Field(default=None, ge=1)
    background: str | None = None


class LearningGoalResponse(BaseModel):
    id: UUID
    knowledge_base_id: UUID
    goal_text: str
    target_level: str | None = None
    duration_days: int | None = None
    background: str | None = None
    created_at: datetime


class LearningPathNodeResponse(BaseModel):
    id: UUID
    learning_path_id: UUID
    title: str
    description: str | None = None
    order_index: int
    difficulty: str | None = None
    estimated_minutes: int | None = None
    prerequisites: list
    key_concepts: list
    status: str
    created_at: datetime
    updated_at: datetime


class LearningPathGenerateResponse(BaseModel):
    learning_path_id: UUID
    title: str
    description: str | None = None
    status: str
    nodes: list[LearningPathNodeResponse]


class LearningPathResponse(BaseModel):
    id: UUID
    knowledge_base_id: UUID
    learning_goal_id: UUID
    title: str
    description: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    nodes: list[LearningPathNodeResponse]

