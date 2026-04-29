from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DocumentChunk, Source
from app.services.chunking_service import TextChunk


class DocumentChunkRepository:
    async def replace_chunks(
        self,
        session: AsyncSession,
        *,
        document: Source,
        chunks: list[TextChunk],
        parser_metadata: dict,
    ) -> list[DocumentChunk]:
        await session.execute(
            delete(DocumentChunk).where(DocumentChunk.source_id == document.id)
        )
        rows: list[DocumentChunk] = []
        for chunk in chunks:
            rows.append(
                DocumentChunk(
                    knowledge_base_id=document.knowledge_base_id,
                    source_id=document.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    char_count=chunk.char_count,
                    metadata_json={
                        **parser_metadata,
                        **chunk.metadata,
                    },
                )
            )
        if rows:
            session.add_all(rows)
        await session.commit()
        return rows

    async def list_chunks_by_document_id(
        self,
        session: AsyncSession,
        document_id: UUID,
    ) -> list[DocumentChunk]:
        result = await session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.source_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        return list(result.scalars().all())

    async def list_chunks_for_embedding(
        self,
        session: AsyncSession,
        document_id: UUID,
        *,
        only_missing: bool = True,
    ) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.source_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        if only_missing:
            stmt = stmt.where(DocumentChunk.embedding.is_(None))
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def update_chunk_embeddings(
        self,
        session: AsyncSession,
        *,
        chunk_embeddings: list[tuple[UUID, list[float]]],
    ) -> int:
        updated = 0
        for chunk_id, embedding in chunk_embeddings:
            await session.execute(
                update(DocumentChunk)
                .where(DocumentChunk.id == chunk_id)
                .values(embedding=embedding)
            )
            updated += 1
        await session.commit()
        return updated

    async def search_by_embedding(
        self,
        session: AsyncSession,
        *,
        query_embedding: list[float],
        top_k: int,
        knowledge_base_id: UUID | None = None,
        document_id: UUID | None = None,
    ) -> list[tuple[DocumentChunk, float]]:
        distance_expr = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")
        stmt = select(DocumentChunk, distance_expr).where(DocumentChunk.embedding.is_not(None))
        if knowledge_base_id is not None:
            stmt = stmt.where(DocumentChunk.knowledge_base_id == knowledge_base_id)
        if document_id is not None:
            stmt = stmt.where(DocumentChunk.source_id == document_id)
        stmt = stmt.order_by(distance_expr.asc()).limit(top_k)
        result = await session.execute(stmt)
        rows = result.all()
        return [(row[0], float(row[1])) for row in rows]
