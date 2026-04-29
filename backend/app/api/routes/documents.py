from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.schemas.document import (
    DocumentChunkResponse,
    DocumentEmbedResponse,
    DocumentMetadataResponse,
    DocumentProcessResponse,
    DocumentStatusResponse,
)
from app.services.document_embedding_service import (
    DocumentEmbeddingError,
    DocumentNotFoundError as EmbeddingDocumentNotFoundError,
    document_embedding_service,
)
from app.services.document_service import (
    DocumentNotFoundError,
    DocumentProcessingError,
    EmptyFileError,
    KnowledgeBaseNotFoundError,
    UnsupportedDocumentTypeError,
    document_service,
)

router = APIRouter(tags=["documents"])


def _to_document_metadata(document) -> DocumentMetadataResponse:
    return DocumentMetadataResponse(
        document_id=document.id,
        filename=document.original_filename or document.title,
        status=document.status,
        size=document.size_bytes,
        content_type=document.content_type,
        created_at=document.created_at,
    )


def _to_document_chunk(chunk) -> DocumentChunkResponse:
    return DocumentChunkResponse(
        id=chunk.id,
        document_id=chunk.source_id,
        chunk_index=chunk.chunk_index,
        content=chunk.content,
        char_count=chunk.char_count,
        metadata=chunk.metadata_json or {},
        created_at=chunk.created_at,
    )


@router.post(
    "/api/knowledge-bases/{knowledge_base_id}/documents/upload",
    response_model=DocumentMetadataResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    knowledge_base_id: UUID,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentMetadataResponse:
    try:
        document = await document_service.upload_document(session, knowledge_base_id, file)
    except KnowledgeBaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except EmptyFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _to_document_metadata(document)


@router.get(
    "/api/knowledge-bases/{knowledge_base_id}/documents",
    response_model=list[DocumentMetadataResponse],
)
async def list_documents(
    knowledge_base_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> list[DocumentMetadataResponse]:
    try:
        documents = await document_service.list_documents(session, knowledge_base_id)
    except KnowledgeBaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return [_to_document_metadata(document) for document in documents]


@router.get(
    "/api/documents/{document_id}/status",
    response_model=DocumentStatusResponse,
)
async def get_document_status(
    document_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> DocumentStatusResponse:
    status_value = await document_service.get_document_status(session, document_id)
    return DocumentStatusResponse(document_id=document_id, status=status_value or "unknown")


@router.post(
    "/api/documents/{document_id}/process",
    response_model=DocumentProcessResponse,
)
async def process_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> DocumentProcessResponse:
    try:
        result = await document_service.process_document(session, document_id)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except UnsupportedDocumentTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except (DocumentProcessingError, EmptyFileError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return DocumentProcessResponse(**result)


@router.get(
    "/api/documents/{document_id}/chunks",
    response_model=list[DocumentChunkResponse],
)
async def list_document_chunks(
    document_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> list[DocumentChunkResponse]:
    try:
        chunks = await document_service.list_document_chunks(session, document_id)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return [_to_document_chunk(chunk) for chunk in chunks]


@router.post(
    "/api/documents/{document_id}/embed",
    response_model=DocumentEmbedResponse,
)
async def embed_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> DocumentEmbedResponse:
    try:
        result = await document_embedding_service.embed_document(session, document_id)
    except EmbeddingDocumentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except DocumentEmbeddingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return DocumentEmbedResponse(**result)
