from pydantic import BaseModel, HttpUrl
from typing import Any, Dict, Literal, Optional, List
from datetime import datetime


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = None
    conversationId: Optional[str] = None
    apiKey: str
    model: str = "gpt-5-mini"
    baseUrl: Optional[str] = None


class DocumentResponse(BaseModel):
    id: str
    title: str
    file_type: str
    status: str
    created_at: datetime
    chunks_count: Optional[int] = None


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]


class SearchResult(BaseModel):
    id: str
    content: str
    document_id: str
    chunk_index: int


class RAGChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = None
    use_rag: bool = True
    use_memory: bool = True
    use_tools: bool = False
    conversationId: Optional[str] = None
    apiKey: str
    model: str = "gpt-5-mini"
    baseUrl: Optional[str] = None


# Memory schemas
class MemoryCreate(BaseModel):
    content: str
    category: str = "fact"  # preference, fact, goal, important
    importance: int = 5  # 1-10


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    importance: Optional[int] = None


class MemoryResponse(BaseModel):
    id: str
    content: str
    category: str
    importance: int
    source: str
    created_at: datetime
    access_count: int


TaskType = Literal["compare_report", "project_plan", "task_breakdown"]
TaskStatus = Literal["draft", "collecting_sources", "ready", "generating", "completed", "failed"]
SourceType = Literal["local_file", "url", "github_repo", "generated_note"]
SourceStatus = Literal["pending", "processing", "ready", "failed"]


class ResearchTaskCreate(BaseModel):
    title: str
    description: str
    task_type: TaskType
    constraints: Optional[str] = None


class ResearchTaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    task_type: Optional[TaskType] = None
    constraints: Optional[str] = None
    status: Optional[TaskStatus] = None


class KnowledgeSourceResponse(BaseModel):
    id: str
    task_id: str
    source_type: SourceType
    title: str
    original_url: Optional[str] = None
    file_path: Optional[str] = None
    summary: Optional[str] = None
    status: SourceStatus
    selected: bool
    metadata_json: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
    chunks_count: int = 0


class ReportSummaryResponse(BaseModel):
    id: str
    task_id: str
    report_type: TaskType
    title: str
    status: str
    created_at: datetime
    updated_at: datetime


class ResearchTaskResponse(BaseModel):
    id: str
    title: str
    description: str
    task_type: TaskType
    constraints: Optional[str] = None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    sources_count: int = 0
    selected_sources_count: int = 0
    reports_count: int = 0
    latest_report: Optional[ReportSummaryResponse] = None


class KnowledgeSourceUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    selected: Optional[bool] = None


class UrlSourceCreate(BaseModel):
    url: HttpUrl
    title: Optional[str] = None
    api_key: Optional[str] = None
    provider: str = "openai"
    base_url: Optional[str] = None
    use_local_embedding: bool = False


class GitHubSourceCreate(BaseModel):
    repo_url: HttpUrl
    branch: Optional[str] = None
    selected_paths: Optional[List[str]] = None
    api_key: Optional[str] = None
    provider: str = "openai"
    base_url: Optional[str] = None
    use_local_embedding: bool = False


class ReportGenerateRequest(BaseModel):
    report_type: Optional[TaskType] = None
    api_key: str
    model: str = "gpt-4.1-mini"
    base_url: Optional[str] = None


class ReportResponse(BaseModel):
    id: str
    task_id: str
    report_type: TaskType
    title: str
    structured_json: Dict[str, Any]
    markdown: str
    citations_json: List[Dict[str, Any]]
    status: str
    created_at: datetime
    updated_at: datetime


class FollowupCreate(BaseModel):
    message: str
    report_id: Optional[str] = None
    api_key: str
    model: str = "gpt-4.1-mini"
    base_url: Optional[str] = None


class FollowupMessageResponse(BaseModel):
    id: str
    task_id: str
    report_id: Optional[str] = None
    role: Literal["user", "assistant"]
    content: str
    citations_json: List[Dict[str, Any]]
    created_at: datetime
