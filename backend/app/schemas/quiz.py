from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class QuizQuestionResponse(BaseModel):
    id: UUID
    type: str
    question: str
    options: list
    concepts: list


class QuizGenerateResponse(BaseModel):
    quiz_id: UUID
    title: str
    questions: list[QuizQuestionResponse]


class QuizAttemptCreate(BaseModel):
    answers: dict = Field(default_factory=dict)


class MasteryUpdateItem(BaseModel):
    concept: str
    mastery_score: float


class QuizAttemptResponse(BaseModel):
    attempt_id: UUID
    score: float
    feedback: dict
    updated_mastery: list[MasteryUpdateItem]


class QuizResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    title: str
    created_at: datetime
    questions: list[QuizQuestionResponse]

