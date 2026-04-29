from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="users_email_key"),)

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    knowledge_bases = relationship("KnowledgeBase", back_populates="user")
    quiz_attempts = relationship("QuizAttempt", back_populates="user")
    mastery_records = relationship("MasteryRecord", back_populates="user")
    agent_runs = relationship("AgentRun", back_populates="user")
