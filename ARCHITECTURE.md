# Architecture

## 1. Overview

LearnFlow Agent is a monorepo full-stack AI application.

```text
frontend/
  Next.js app

backend/
  FastAPI app

postgres/
  relational data + pgvector chunks

redis/
  background jobs and cache

minio/
  object storage for uploaded files

langgraph/
  agent workflow orchestration
```

## 2. System Components

### Frontend

Responsibilities:

- Knowledge-base dashboard
- Source upload UI
- Chat / QA UI
- Learning path visualization
- Lesson reader
- Quiz interface
- Progress dashboard

### Backend

Responsibilities:

- REST API
- Auth
- Knowledge-base CRUD
- Source ingestion
- Chunking and embedding
- Retrieval
- Agent workflow execution
- Quiz evaluation
- Progress tracking

### Database

PostgreSQL stores:

- Users
- Knowledge bases
- Sources
- Chunks
- Learning paths
- Lessons
- Quizzes
- Attempts
- Mastery records
- Agent runs

pgvector stores embeddings for document chunks.

### Object Storage

MinIO stores uploaded source files.

### Redis

Redis is used for:

- Background task queue
- Cache
- Agent run status

## 3. Agent Layer

LangGraph is used for workflow orchestration.

Main workflows:

### Knowledge Base QA Workflow

```text
user question
-> validate knowledge base
-> retrieve relevant chunks
-> rerank chunks
-> generate grounded answer
-> attach citations
-> save agent run
```

### Learning Path Generation Workflow

```text
learning goal
-> retrieve representative chunks
-> extract concepts
-> identify prerequisites
-> cluster concepts
-> order by difficulty
-> generate learning path nodes
-> save learning path
```

### Lesson Generation Workflow

```text
learning path node
-> retrieve supporting chunks
-> generate lesson
-> generate examples
-> generate summary
-> attach citations
```

### Quiz Generation Workflow

```text
lesson
-> extract key concepts
-> generate questions
-> generate answer keys
-> save quiz
```

### Answer Evaluation Workflow

```text
quiz attempt
-> evaluate answer
-> explain mistakes
-> update mastery
-> recommend next action
```

## 4. Retrieval Design

Initial retrieval:

- Filter by knowledge_base_id
- Vector similarity search
- Optional keyword search
- Optional reranking

Future retrieval:

- Hybrid search
- Metadata filters
- Concept-aware retrieval
- Learning-stage-aware retrieval

## 5. API Style

Use REST for MVP.

Example routes:

```text
/api/knowledge-bases
/api/knowledge-bases/{id}/sources
/api/knowledge-bases/{id}/chat
/api/knowledge-bases/{id}/learning-goals
/api/learning-paths/{id}
/api/lessons/{id}
/api/quizzes/{id}
/api/quiz-attempts
/api/progress
```

## 6. Engineering Principles

- Keep the MVP simple.
- Prefer explicit workflows over hidden magic.
- Keep Agent workflow input/output schemas typed.
- Persist important Agent runs.
- Every generated learning artifact should be traceable to sources where possible.