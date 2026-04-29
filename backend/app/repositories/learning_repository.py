from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import LearningGoal, LearningPath, LearningPathNode, Lesson


class LearningRepository:
    async def create_learning_goal(
        self,
        session: AsyncSession,
        *,
        knowledge_base_id: UUID,
        goal_text: str,
        target_level: str | None,
        duration_days: int | None,
        background: str | None,
    ) -> LearningGoal:
        learning_goal = LearningGoal(
            knowledge_base_id=knowledge_base_id,
            goal_text=goal_text,
            target_level=target_level,
            duration_days=duration_days,
            background=background,
        )
        session.add(learning_goal)
        await session.commit()
        await session.refresh(learning_goal)
        return learning_goal

    async def get_learning_goal_by_id(
        self,
        session: AsyncSession,
        learning_goal_id: UUID,
    ) -> LearningGoal | None:
        result = await session.execute(
            select(LearningGoal).where(LearningGoal.id == learning_goal_id)
        )
        return result.scalar_one_or_none()

    async def create_learning_path_with_nodes(
        self,
        session: AsyncSession,
        *,
        knowledge_base_id: UUID,
        learning_goal_id: UUID,
        title: str,
        description: str | None,
        nodes: list[dict],
        status: str = "ready",
    ) -> LearningPath:
        learning_path = LearningPath(
            knowledge_base_id=knowledge_base_id,
            learning_goal_id=learning_goal_id,
            title=title,
            description=description,
            status=status,
        )
        session.add(learning_path)
        await session.flush()

        node_rows: list[LearningPathNode] = []
        for index, node in enumerate(nodes, start=1):
            node_rows.append(
                LearningPathNode(
                    learning_path_id=learning_path.id,
                    title=node["title"],
                    description=node.get("description"),
                    order_index=node.get("order_index", index),
                    difficulty=node.get("difficulty"),
                    estimated_minutes=node.get("estimated_minutes"),
                    prerequisites=node.get("prerequisites", []),
                    key_concepts=node.get("key_concepts", []),
                    status="pending",
                    metadata_json=node.get("metadata", {}),
                )
            )
        if node_rows:
            session.add_all(node_rows)
        await session.commit()

        return await self.get_learning_path_by_id(session, learning_path.id)  # type: ignore[return-value]

    async def get_learning_path_by_id(
        self,
        session: AsyncSession,
        learning_path_id: UUID,
    ) -> LearningPath | None:
        result = await session.execute(
            select(LearningPath)
            .options(selectinload(LearningPath.nodes))
            .where(LearningPath.id == learning_path_id)
        )
        return result.scalar_one_or_none()

    async def get_learning_path_node_by_id(
        self,
        session: AsyncSession,
        learning_path_node_id: UUID,
    ) -> LearningPathNode | None:
        result = await session.execute(
            select(LearningPathNode)
            .options(selectinload(LearningPathNode.learning_path))
            .where(LearningPathNode.id == learning_path_node_id)
        )
        return result.scalar_one_or_none()

    async def create_lesson(
        self,
        session: AsyncSession,
        *,
        learning_path_node_id: UUID,
        title: str,
        content_markdown: str,
        summary: str | None,
        examples: list,
        citations: list,
    ) -> Lesson:
        lesson = Lesson(
            learning_path_node_id=learning_path_node_id,
            title=title,
            content_markdown=content_markdown,
            summary=summary,
            examples=examples,
            citations=citations,
        )
        session.add(lesson)
        await session.commit()
        await session.refresh(lesson)
        return lesson

    async def get_lesson_by_id(
        self,
        session: AsyncSession,
        lesson_id: UUID,
    ) -> Lesson | None:
        result = await session.execute(select(Lesson).where(Lesson.id == lesson_id))
        return result.scalar_one_or_none()
