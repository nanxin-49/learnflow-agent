from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid

Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255))
    file_type = Column(String(50))
    file_path = Column(String(500))
    status = Column(String(20), default="processing")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"))
    content = Column(Text)
    chunk_index = Column(Integer)
    embedding = Column(Vector)
    
    document = relationship("Document", back_populates="chunks")


class ResearchTask(Base):
    __tablename__ = "research_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    task_type = Column(String(50), nullable=False)
    constraints = Column(Text, nullable=True)
    status = Column(String(30), default="draft", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sources = relationship(
        "KnowledgeSource",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="KnowledgeSource.created_at",
    )
    chunks = relationship(
        "ResearchDocumentChunk",
        back_populates="task",
        cascade="all, delete-orphan",
    )
    reports = relationship(
        "Report",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="Report.created_at",
    )
    followups = relationship(
        "FollowupMessage",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="FollowupMessage.created_at",
    )


class KnowledgeSource(Base):
    __tablename__ = "knowledge_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    source_type = Column(String(30), nullable=False)
    title = Column(String(255), nullable=False)
    original_url = Column(String(1000), nullable=True)
    file_path = Column(String(1000), nullable=True)
    summary = Column(Text, nullable=True)
    status = Column(String(30), default="pending", nullable=False)
    selected = Column(Boolean, default=True, nullable=False)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    task = relationship("ResearchTask", back_populates="sources")
    chunks = relationship(
        "ResearchDocumentChunk",
        back_populates="source",
        cascade="all, delete-orphan",
        order_by="ResearchDocumentChunk.chunk_index",
    )


class ResearchDocumentChunk(Base):
    __tablename__ = "research_document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    source_id = Column(UUID(as_uuid=True), ForeignKey("knowledge_sources.id"), nullable=False)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    embedding = Column(Vector, nullable=True)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("ResearchTask", back_populates="chunks")
    source = relationship("KnowledgeSource", back_populates="chunks")


class Report(Base):
    __tablename__ = "reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    report_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    structured_json = Column(JSON, default=dict)
    markdown = Column(Text, nullable=False)
    citations_json = Column(JSON, default=list)
    status = Column(String(30), default="completed", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    task = relationship("ResearchTask", back_populates="reports")
    followups = relationship("FollowupMessage", back_populates="report")


class FollowupMessage(Base):
    __tablename__ = "followup_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id"), nullable=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    citations_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("ResearchTask", back_populates="followups")
    report = relationship("Report", back_populates="followups")

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255))
    model = Column(String(100), default="gpt-4o-mini")  # 使用的模型
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    message_count = Column(Integer, default=0)  # 消息数量统计
    total_tokens = Column(Integer, default=0)  # 累计 token 数
    is_active = Column(Integer, default=1)  # 软删除标记
    summary = Column(Text, nullable=True)  # 对话摘要（压缩后的历史）
    summary_tokens = Column(Integer, default=0)  # 摘要 token 数

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"))
    role = Column(String(20))
    content = Column(Text)
    tokens = Column(Integer, default=0)  # 该消息的 token 数
    is_summarized = Column(Integer, default=0)  # 是否已被摘要压缩
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")

class Memory(Base):
    __tablename__ = "memories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content = Column(Text, nullable=False)
    category = Column(String(50), default="fact")
    importance = Column(Integer, default=5)
    source = Column(String(255))
    embedding = Column(Vector)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    access_count = Column(Integer, default=0)
    last_accessed = Column(DateTime)


class MemorySetting(Base):
    __tablename__ = "memory_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
