from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.document_chunk_repository import DocumentChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.services.chunking_service import CharacterChunker, chunking_service
from app.services.knowledge_base_service import KnowledgeBaseService, knowledge_base_service
from app.services.parser_service import (
    DocumentParseError,
    DocumentParser,
    UnsupportedDocumentTypeError,
    parser_service,
)
from app.services.status_store import IngestionStatusStore, status_store
from app.services.storage_service import StorageService, storage_service


class KnowledgeBaseNotFoundError(Exception):
    pass


class EmptyFileError(Exception):
    pass


class DocumentNotFoundError(Exception):
    pass


class DocumentProcessingError(Exception):
    pass


class DocumentService:
    def __init__(
        self,
        repository: DocumentRepository | None = None,
        chunk_repository: DocumentChunkRepository | None = None,
        storage: StorageService | None = None,
        parser: DocumentParser | None = None,
        chunker: CharacterChunker | None = None,
        ingestion_status_store: IngestionStatusStore | None = None,
        kb_service: KnowledgeBaseService | None = None,
    ) -> None:
        self.repository = repository or DocumentRepository()
        self.chunk_repository = chunk_repository or DocumentChunkRepository()
        self.storage = storage or storage_service
        self.parser = parser or parser_service
        self.chunker = chunker or chunking_service
        self.ingestion_status_store = ingestion_status_store or status_store
        self.kb_service = kb_service or knowledge_base_service

    async def upload_document(
        self,
        session: AsyncSession,
        knowledge_base_id: UUID,
        file: UploadFile,
    ):
        kb = await self.kb_service.get_knowledge_base(session, knowledge_base_id)
        if kb is None:
            raise KnowledgeBaseNotFoundError("Knowledge base not found")

        filename = file.filename or "uploaded-file"
        file_bytes = await file.read()
        if len(file_bytes) == 0:
            raise EmptyFileError("Uploaded file is empty")

        object_name = f"knowledge-bases/{knowledge_base_id}/{uuid4()}-{filename}"
        storage_path = await self.storage.upload_bytes(
            object_name=object_name,
            data=file_bytes,
            content_type=file.content_type,
        )

        document = await self.repository.create_document_metadata(
            session,
            knowledge_base_id=knowledge_base_id,
            source_type=self._detect_source_type(filename),
            filename=filename,
            storage_path=storage_path,
            content_type=file.content_type,
            size_bytes=len(file_bytes),
            metadata_json={
                "object_name": object_name,
                "storage_path": storage_path,
            },
            status="uploaded",
        )
        try:
            await self.ingestion_status_store.set_document_status(document.id, "uploaded")
        except Exception:
            # Redis status scaffolding should not block upload success.
            pass
        return document

    async def list_documents(self, session: AsyncSession, knowledge_base_id: UUID):
        kb = await self.kb_service.get_knowledge_base(session, knowledge_base_id)
        if kb is None:
            raise KnowledgeBaseNotFoundError("Knowledge base not found")
        return await self.repository.list_documents(session, knowledge_base_id)

    async def get_document_status(
        self, session: AsyncSession, document_id: UUID
    ) -> str | None:
        try:
            status_value = await self.ingestion_status_store.get_document_status(document_id)
            if status_value is not None:
                return status_value
        except Exception:
            pass

        document = await self.repository.get_document_by_id(session, document_id)
        return document.status if document is not None else None

    async def process_document(self, session: AsyncSession, document_id: UUID) -> dict:
        document = await self.repository.get_document_by_id(session, document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found")

        await self.repository.update_document_status(
            session,
            document=document,
            status="processing",
            error_message=None,
        )
        await self._set_ingestion_status(document.id, "processing")

        try:
            if not document.storage_path:
                raise DocumentProcessingError("Document has no storage path")
            file_bytes = await self.storage.download_bytes(document.storage_path)
            parsed_document = await self.parser.parse(
                filename=document.original_filename or document.title,
                file_bytes=file_bytes,
                content_type=document.content_type,
            )
            if not parsed_document.text:
                raise DocumentProcessingError("Parsed document is empty")

            chunks = self.chunker.split(parsed_document.text)
            created_chunks = await self.chunk_repository.replace_chunks(
                session,
                document=document,
                chunks=chunks,
                parser_metadata=parsed_document.metadata,
            )
            await self.repository.update_document_status(
                session,
                document=document,
                status="parsed",
                error_message=None,
            )
            await self._set_ingestion_status(document.id, "parsed")
            return {
                "document_id": document.id,
                "status": "parsed",
                "chunk_count": len(created_chunks),
                "error_message": None,
            }
        except (
            UnsupportedDocumentTypeError,
            DocumentParseError,
            DocumentProcessingError,
            ValueError,
        ) as exc:
            await self.repository.update_document_status(
                session,
                document=document,
                status="failed",
                error_message=str(exc),
            )
            await self._set_ingestion_status(document.id, "failed")
            raise
        except Exception as exc:
            await self.repository.update_document_status(
                session,
                document=document,
                status="failed",
                error_message=str(exc),
            )
            await self._set_ingestion_status(document.id, "failed")
            raise DocumentProcessingError(str(exc))

    async def list_document_chunks(
        self, session: AsyncSession, document_id: UUID
    ) -> list:
        document = await self.repository.get_document_by_id(session, document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found")
        return await self.chunk_repository.list_chunks_by_document_id(session, document_id)

    async def _set_ingestion_status(self, document_id: UUID, status: str) -> None:
        try:
            await self.ingestion_status_store.set_document_status(document_id, status)
        except Exception:
            pass

    @staticmethod
    def _detect_source_type(filename: str) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix == ".pdf":
            return "pdf"
        if suffix in {".md", ".markdown"}:
            return "markdown"
        if suffix == ".txt":
            return "txt"
        return "file"


document_service = DocumentService()
