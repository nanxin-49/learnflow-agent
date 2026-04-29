from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    LearningPathNode,
    Lesson,
    MasteryRecord,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    User,
)


class QuizRepository:
    async def get_lesson_by_id(
        self,
        session: AsyncSession,
        lesson_id: UUID,
    ) -> Lesson | None:
        result = await session.execute(
            select(Lesson)
            .options(
                selectinload(Lesson.learning_path_node).selectinload(
                    LearningPathNode.learning_path
                )
            )
            .where(Lesson.id == lesson_id)
        )
        return result.scalar_one_or_none()

    async def create_quiz_with_questions(
        self,
        session: AsyncSession,
        *,
        lesson_id: UUID,
        title: str,
        questions: list[dict],
    ) -> Quiz:
        quiz = Quiz(lesson_id=lesson_id, title=title)
        session.add(quiz)
        await session.flush()

        question_rows: list[QuizQuestion] = []
        for item in questions:
            question_rows.append(
                QuizQuestion(
                    quiz_id=quiz.id,
                    type=item.get("type", "single_choice"),
                    question=item["question"],
                    options=item.get("options", []),
                    correct_answer=item.get("correct_answer", {}),
                    explanation=item.get("explanation"),
                    concepts=item.get("concepts", []),
                )
            )
        if question_rows:
            session.add_all(question_rows)
        await session.commit()
        return await self.get_quiz_by_id(session, quiz.id)  # type: ignore[return-value]

    async def get_quiz_by_id(
        self,
        session: AsyncSession,
        quiz_id: UUID,
    ) -> Quiz | None:
        result = await session.execute(
            select(Quiz)
            .options(
                selectinload(Quiz.questions),
                selectinload(Quiz.lesson)
                .selectinload(Lesson.learning_path_node)
                .selectinload(LearningPathNode.learning_path),
            )
            .where(Quiz.id == quiz_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create_default_user(
        self,
        session: AsyncSession,
        *,
        email: str,
        name: str | None,
    ) -> User:
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is not None:
            return user
        user = User(email=email, name=name)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def create_quiz_attempt(
        self,
        session: AsyncSession,
        *,
        quiz_id: UUID,
        user_id: UUID,
        answers: dict,
        score: float,
        feedback: dict,
    ) -> QuizAttempt:
        attempt = QuizAttempt(
            quiz_id=quiz_id,
            user_id=user_id,
            answers=answers,
            score=score,
            feedback=feedback,
        )
        session.add(attempt)
        await session.commit()
        await session.refresh(attempt)
        return attempt

    async def get_mastery_records(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        knowledge_base_id: UUID,
        concepts: list[str],
    ) -> dict[str, MasteryRecord]:
        if not concepts:
            return {}
        result = await session.execute(
            select(MasteryRecord).where(
                MasteryRecord.user_id == user_id,
                MasteryRecord.knowledge_base_id == knowledge_base_id,
                MasteryRecord.concept.in_(concepts),
            )
        )
        rows = list(result.scalars().all())
        return {row.concept: row for row in rows}

    async def upsert_mastery_records(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        knowledge_base_id: UUID,
        concept_scores: dict[str, float],
        practiced_at: datetime,
        next_review_at: datetime,
    ) -> list[MasteryRecord]:
        existing = await self.get_mastery_records(
            session,
            user_id=user_id,
            knowledge_base_id=knowledge_base_id,
            concepts=list(concept_scores.keys()),
        )
        updated_rows: list[MasteryRecord] = []
        for concept, new_score in concept_scores.items():
            row = existing.get(concept)
            if row is None:
                row = MasteryRecord(
                    user_id=user_id,
                    knowledge_base_id=knowledge_base_id,
                    concept=concept,
                    mastery_score=new_score,
                    last_practiced_at=practiced_at,
                    next_review_at=next_review_at,
                    feedback={"latest_score": new_score},
                )
                session.add(row)
            else:
                row.mastery_score = round((row.mastery_score * 0.7) + (new_score * 0.3), 4)
                row.last_practiced_at = practiced_at
                row.next_review_at = next_review_at
                row.feedback = {"latest_score": new_score}
            updated_rows.append(row)

        await session.commit()
        for row in updated_rows:
            await session.refresh(row)
        return updated_rows

