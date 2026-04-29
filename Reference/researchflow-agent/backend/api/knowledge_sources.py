from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.database import KnowledgeSource
from models.schemas import GitHubSourceCreate, KnowledgeSourceUpdate, UrlSourceCreate
from services.github_ingestion_service import github_ingestion_service
from services.source_ingestion_service import source_ingestion_service
from services.url_ingestion_service import url_ingestion_service

router = APIRouter(prefix="/api/tasks/{task_id}/sources", tags=["knowledge-sources"])


def serialize_source(source: KnowledgeSource) -> dict:
    loaded_chunks = source.__dict__.get("chunks")
    return {
        "id": str(source.id),
        "task_id": str(source.task_id),
        "source_type": source.source_type,
        "title": source.title,
        "original_url": source.original_url,
        "file_path": source.file_path,
        "summary": source.summary,
        "status": source.status,
        "selected": source.selected,
        "metadata_json": source.metadata_json or {},
        "created_at": source.created_at,
        "updated_at": source.updated_at,
        "chunks_count": len(loaded_chunks) if loaded_chunks is not None else 0,
    }


@router.get("")
async def list_sources(task_id: str, session: AsyncSession = Depends(get_session)):
    sources = await source_ingestion_service.list_sources(session, task_id)
    return [serialize_source(source) for source in sources]


@router.post("/upload")
async def upload_source(
    task_id: str,
    file: UploadFile = File(...),
    api_key: str = "",
    provider: str = "openai",
    base_url: str = "",
    use_local_embedding: bool = False,
    session: AsyncSession = Depends(get_session),
):
    content = await file.read()
    try:
        source = await source_ingestion_service.create_local_file_source(
            session=session,
            task_id=task_id,
            filename=file.filename or "uploaded-file",
            content=content,
            api_key=api_key,
            provider=provider,
            base_url=base_url or None,
            use_local_embedding=use_local_embedding,
        )
        return serialize_source(source)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.post("/url")
async def import_url_source(
    task_id: str,
    data: UrlSourceCreate,
    session: AsyncSession = Depends(get_session),
):
    try:
        fetched = await url_ingestion_service.fetch_readable_text(str(data.url))
        if not fetched["text"].strip():
            raise ValueError("No readable text was extracted from the URL")
        source = await source_ingestion_service.create_text_source(
            session=session,
            task_id=task_id,
            source_type="url",
            title=data.title or fetched["title"],
            text=fetched["text"],
            original_url=fetched["final_url"],
            metadata={"domain": fetched["domain"], "extracted_title": fetched["title"]},
            api_key=data.api_key or "",
            provider=data.provider,
            base_url=data.base_url,
            use_local_embedding=data.use_local_embedding,
        )
        return serialize_source(source)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"URL import failed: {exc}")


@router.post("/github")
async def import_github_source(
    task_id: str,
    data: GitHubSourceCreate,
    session: AsyncSession = Depends(get_session),
):
    try:
        fetched = await github_ingestion_service.fetch_docs_config_first(
            str(data.repo_url),
            branch=data.branch,
            selected_paths=data.selected_paths,
        )
        if not fetched["text"].strip():
            raise ValueError("No docs/config files were found for ingestion")
        metadata = {
            "repo_url": str(data.repo_url),
            "owner": fetched["owner"],
            "repo_name": fetched["repo"],
            "branch": fetched["branch"],
            "selected_paths": [item["path"] for item in fetched["files"]],
            "detected_stack": fetched["detected_stack"],
            "ingest_summary": f"Imported {len(fetched['files'])} docs/config files",
        }
        source = await source_ingestion_service.create_text_source(
            session=session,
            task_id=task_id,
            source_type="github_repo",
            title=f"{fetched['owner']}/{fetched['repo']}",
            text=fetched["text"],
            original_url=str(data.repo_url),
            metadata=metadata,
            api_key=data.api_key or "",
            provider=data.provider,
            base_url=data.base_url,
            use_local_embedding=data.use_local_embedding,
        )
        return serialize_source(source)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"GitHub import failed: {exc}")


@router.patch("/{source_id}")
async def update_source(
    task_id: str,
    source_id: str,
    data: KnowledgeSourceUpdate,
    session: AsyncSession = Depends(get_session),
):
    source = await source_ingestion_service.update_source(
        session=session,
        task_id=task_id,
        source_id=source_id,
        title=data.title,
        summary=data.summary,
        selected=data.selected,
    )
    if source is None:
        raise HTTPException(404, "Source not found")
    return serialize_source(source)


@router.delete("/{source_id}")
async def delete_source(
    task_id: str, source_id: str, session: AsyncSession = Depends(get_session)
):
    deleted = await source_ingestion_service.delete_source(session, task_id, source_id)
    if not deleted:
        raise HTTPException(404, "Source not found")
    return {"success": True}
