from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Source


class DocumentRepository:
    async def create_document_metadata(
        self,
        session: AsyncSession,
        *,
        knowledge_base_id: UUID,
        source_type: str,
        filename: str,
        storage_path: str,
        content_type: str | None,
        size_bytes: int,
        metadata_json: dict,
        status: str = "uploaded",
    ) -> Source:
        document = Source(
            knowledge_base_id=knowledge_base_id,
            type=source_type,
            title=filename,
            original_filename=filename,
            storage_path=storage_path,
            status=status,
            content_type=content_type,
            size_bytes=size_bytes,
            metadata_json=metadata_json,
        )
        session.add(document)
        await session.commit()
        await session.refresh(document)
        return document

    async def list_documents(
        self, session: AsyncSession, knowledge_base_id: UUID
    ) -> list[Source]:
        result = await session.execute(
            select(Source)
            .where(Source.knowledge_base_id == knowledge_base_id)
            .order_by(Source.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_document_by_id(
        self, session: AsyncSession, document_id: UUID
    ) -> Source | None:
        result = await session.execute(select(Source).where(Source.id == document_id))
        return result.scalar_one_or_none()

    async def get_documents_by_ids(
        self, session: AsyncSession, document_ids: list[UUID]
    ) -> dict[UUID, Source]:
        if not document_ids:
            return {}
        result = await session.execute(select(Source).where(Source.id.in_(document_ids)))
        rows = list(result.scalars().all())
        return {row.id: row for row in rows}

    async def update_document_status(
        self,
        session: AsyncSession,
        *,
        document: Source,
        status: str,
        error_message: str | None = None,
    ) -> Source:
        document.status = status
        document.error_message = error_message
        await session.commit()
        await session.refresh(document)
        return document
