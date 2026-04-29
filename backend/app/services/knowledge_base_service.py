from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import KnowledgeBase, User
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseUpdate


class KnowledgeBaseService:
    async def _get_or_create_default_user(self, session: AsyncSession) -> User:
        result = await session.execute(
            select(User).where(User.email == settings.default_user_email)
        )
        user = result.scalar_one_or_none()
        if user is not None:
            return user

        user = User(
            email=settings.default_user_email,
            name=settings.default_user_name,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def create_knowledge_base(
        self, session: AsyncSession, data: KnowledgeBaseCreate
    ) -> KnowledgeBase:
        user = await self._get_or_create_default_user(session)
        knowledge_base = KnowledgeBase(
            user_id=user.id,
            name=data.name,
            description=data.description,
            topic=data.topic,
        )
        session.add(knowledge_base)
        await session.commit()
        await session.refresh(knowledge_base)
        return knowledge_base

    async def list_knowledge_bases(self, session: AsyncSession) -> list[KnowledgeBase]:
        user = await self._get_or_create_default_user(session)
        result = await session.execute(
            select(KnowledgeBase)
            .where(KnowledgeBase.user_id == user.id)
            .order_by(KnowledgeBase.updated_at.desc())
        )
        return list(result.scalars().all())

    async def get_knowledge_base(
        self, session: AsyncSession, knowledge_base_id: UUID
    ) -> KnowledgeBase | None:
        user = await self._get_or_create_default_user(session)
        result = await session.execute(
            select(KnowledgeBase).where(
                KnowledgeBase.id == knowledge_base_id,
                KnowledgeBase.user_id == user.id,
            )
        )
        return result.scalar_one_or_none()

    async def update_knowledge_base(
        self,
        session: AsyncSession,
        knowledge_base_id: UUID,
        data: KnowledgeBaseUpdate,
    ) -> KnowledgeBase | None:
        knowledge_base = await self.get_knowledge_base(session, knowledge_base_id)
        if knowledge_base is None:
            return None

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(knowledge_base, field, value)

        await session.commit()
        await session.refresh(knowledge_base)
        return knowledge_base

    async def delete_knowledge_base(
        self, session: AsyncSession, knowledge_base_id: UUID
    ) -> bool:
        knowledge_base = await self.get_knowledge_base(session, knowledge_base_id)
        if knowledge_base is None:
            return False

        await session.delete(knowledge_base)
        await session.commit()
        return True


knowledge_base_service = KnowledgeBaseService()
