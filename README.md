# LearnFlow Agent

LearnFlow Agent is a portfolio-focused AI learning application built around a clear product thesis:

> not a generic chatbot, not only document QA, but a multi-knowledge-base learning agent that turns raw materials into grounded answers, structured learning paths, lessons, quizzes, and progress signals.

In product terms, it helps users move through this loop:

```text
materials -> knowledge base -> question answering -> learning goal -> learning path -> lesson -> quiz -> mastery tracking
```

## What Is Already Working

The current MVP already supports the full 9-step demo flow in the web workbench:

1. Create and select a knowledge base
2. Upload a document into that knowledge base
3. Parse and chunk the document
4. Generate embeddings and store them in PostgreSQL + pgvector
5. Ask grounded QA questions with source citations
6. Create a learning goal
7. Generate a structured learning path with LangGraph
8. Generate a lesson with citations from selected path node
9. Generate a quiz, submit an attempt, and update concept-level mastery

The most recent visible end-to-end run is documented here:

- [Current workbench result](E:/AAA_NEED/learnflow-agent/docs/workbench-current-state.md)

That run shows a complete UI flow with:

- 1 uploaded sample document
- 1 parsed chunk
- successful embedding
- grounded QA output
- a 5-node learning path
- lesson generation
- quiz generation
- quiz scoring and mastery updates

## Why This Project Exists

This project is designed as a strong Agent Developer portfolio piece. The point is not only to show model calls, but to demonstrate:

- explicit workflow orchestration with LangGraph
- grounded retrieval over user-owned knowledge bases
- traceable learning artifact generation
- backend-first engineering discipline
- full-stack delivery with a runnable demo and CI

The product target is self-learners studying technical topics such as:

- AI agent development
- RAG systems
- LangGraph
- LLM application engineering
- backend engineering

## Implemented Now vs Planned

### Implemented Now

- Multi-knowledge-base CRUD
- Document upload for learning materials
- Parsing, chunking, embedding, and vector retrieval
- Knowledge-base QA with citations
- Learning goal creation
- Learning path generation
- Lesson generation
- Quiz generation
- Quiz attempt evaluation
- Basic mastery/progress updates
- Single-page frontend MVP workbench
- Frontend same-origin proxy via `/api/learnflow/*`
- CI for backend and frontend quality gates
- Real integration E2E test path for live provider validation

### Planned / Future

- Full auth and real multi-user identity flow
- More production-grade progress dashboarding
- Richer retrieval strategies and reranking
- More polished multi-page product UX beyond the single-page workbench
- Stronger evaluation/observability depth and portfolio polish

## Design Decisions

### Why LangGraph

LangGraph is used to make the core AI workflows explicit and inspectable. That is important both for engineering quality and for portfolio storytelling: the workflows are not hidden in route handlers or opaque agent wrappers.

### Why PostgreSQL + pgvector

The MVP keeps transactional entities and vector retrieval in one system. That reduces operational complexity while still supporting a grounded RAG workflow over document chunks.

### Why provider abstraction

The backend is not hardcoded to one model vendor. It uses an OpenAI-compatible provider layer so the project can run with Qwen / DashScope now and remain portable to other providers later.

### Why the single-page workbench

The frontend is intentionally optimized for demo clarity. The 9-step workbench allows a reviewer to validate the entire ingestion-to-learning loop quickly instead of clicking through unfinished multi-page UI.

## Architecture Snapshot

The monorepo is split into:

- `frontend/`: Next.js App Router, TypeScript, Tailwind CSS, TanStack Query, Zustand
- `backend/`: FastAPI, async SQLAlchemy, PostgreSQL, pgvector, Redis, MinIO, LangGraph
- `docs/`: product, architecture, API, workflow, and setup documentation

Key technical layers:

- REST API backend for CRUD, ingestion, QA, learning, lesson, and quiz flows
- PostgreSQL tables for domain entities plus pgvector for chunk embeddings
- MinIO for uploaded file storage
- Redis for lightweight status/background-oriented support
- LangGraph workflows for QA and learning generation chains

Supporting docs:

- [Architecture](E:/AAA_NEED/learnflow-agent/ARCHITECTURE.md)
- [Agent Workflows](E:/AAA_NEED/learnflow-agent/docs/AGENT_WORKFLOWS.md)
- [API Contract](E:/AAA_NEED/learnflow-agent/docs/API_CONTRACT.md)
- [Data Model](E:/AAA_NEED/learnflow-agent/docs/DATA_MODEL.md)

## Current Workflow Coverage

### Knowledge-base QA

- retrieve relevant chunks from the selected knowledge base
- generate a grounded answer
- attach citation metadata and retrieved chunk payloads

### Learning path generation

- create a learning goal
- ask the model for structured JSON path output
- validate and persist path nodes

### Lesson generation

- retrieve supporting chunks for a selected path node
- generate lesson content and citations

### Quiz and mastery

- generate quiz questions from lesson content
- submit answers
- score the attempt
- update concept-level mastery records

## Fastest Way To Validate The Project

### Windows happy path

From repo root:

```powershell
.\scripts\dev-oneclick.ps1
```

Then open:

- `http://localhost:3000`

And run the 9-step workbench flow.

### Detailed setup and troubleshooting

- [Developer setup](E:/AAA_NEED/learnflow-agent/docs/dev-setup.md)
- [Frontend workbench guide](E:/AAA_NEED/learnflow-agent/docs/frontend-guide.md)

## Validation And Engineering Quality

The project already includes concrete engineering signals beyond a demo-only prototype.

### Backend

- `pytest`
- `ruff`
- `mypy`
- Alembic migrations
- real integration HTTP flow test

### Frontend

- `lint`
- `type-check`
- `build`

### CI

- GitHub Actions workflow at `.github/workflows/ci.yml`
- backend tests on Python 3.12
- frontend build on Node 20

Recent completion status is tracked here:

- [Task status](E:/AAA_NEED/learnflow-agent/TASK_STATUS.md)

## Local Development

For local development details, do not use this README as the only source of truth. Use:

- [Developer setup](E:/AAA_NEED/learnflow-agent/docs/dev-setup.md)

Important operational notes:

- backend runtime target is Python 3.12
- frontend runs on `http://localhost:3000`
- backend runs on `http://localhost:8000`
- on Windows, backend should be started through `main.py` or `dev-oneclick.ps1`, not `uvicorn main:app --reload`

## Environment And Provider Notes

Canonical model variables are:

- `LLM_PROVIDER`
- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`
- `EMBEDDING_PROVIDER`
- `EMBEDDING_API_KEY`
- `EMBEDDING_BASE_URL`
- `EMBEDDING_MODEL`
- `EMBEDDING_DIMENSION`
- `EMBEDDING_BATCH_SIZE`

The project currently prefers DashScope / Qwen-compatible endpoints, but the provider layer is intentionally OpenAI-compatible.

For complete environment setup guidance, use:

- [Developer setup](E:/AAA_NEED/learnflow-agent/docs/dev-setup.md)

## Current Limitations

- Auth is not productized yet; the default user is still a placeholder identity
- The UI is a demo-first single-page workbench, not a complete multi-page end-user product
- Real integration tests require valid live provider keys and consume quota
- Lesson and quiz quality depends on source chunk coverage; when source material is thin, generated educational content can expose those gaps
- Evaluation and observability are represented in architecture/docs, but not yet fully productized in the running MVP

## Portfolio Value

This repository demonstrates a practical full-stack AI system with:

- Agentic RAG over user-uploaded materials
- explicit workflow orchestration
- structured educational artifact generation
- typed backend services and API contracts
- working frontend demo flow
- CI and validation discipline

That combination is the point of the project: not just prompting a model, but building a small, inspectable, end-to-end AI product with clear engineering tradeoffs.
