# AGENTS.md

## Project Name

LearnFlow Agent

## Product Goal

Build an AI-powered learning knowledge-base application for self-learners.

Users can create multiple knowledge bases, upload learning materials, ask questions against selected knowledge bases, and generate Duolingo-like personalized learning paths based on uploaded content.

The project is intended as a portfolio project for an Agent Developer role. Prioritize clear architecture, Agentic RAG workflows, LangGraph usage, evaluation, and production-style engineering practices.

## Product Positioning

This is not a generic chatbot.

This is not only a document QA system.

This is not only a report generator.

The core product is:

AI knowledge-base-driven personalized learning agent.

## Target User

Self-learners who are studying a new technical domain, such as:

- Agent development
- RAG systems
- LangGraph
- LLM application engineering
- Backend engineering
- AI product engineering

## Core User Flow

1. User creates a knowledge base.
2. User uploads materials into that knowledge base.
3. System parses, chunks, embeds, and indexes the materials.
4. User provides a learning goal.
5. System generates a structured learning path.
6. User studies lessons generated from the knowledge base.
7. User completes quizzes and exercises.
8. System evaluates answers and updates mastery state.
9. System recommends the next lesson or review task.

## Required Architecture

Use a monorepo structure:

- `frontend/`: Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui
- `backend/`: FastAPI, Python, SQLAlchemy async, Pydantic v2
- `docs/`: product and architecture documentation
- Docker Compose for local development

## Required Backend Stack

- FastAPI
- Python 3.12+
- SQLAlchemy async
- Alembic
- PostgreSQL
- pgvector
- Redis
- MinIO or S3-compatible object storage
- LangGraph
- LlamaIndex or LangChain retriever layer
- OpenAI-compatible model provider abstraction
- pytest
- Qwen text-embedding-v3 through DashScope OpenAI-compatible API

## Required Frontend Stack

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- TanStack Query
- Zustand
- React Flow or custom learning path visualization
- Markdown rendering for lessons

## Agent Architecture

Use LangGraph for core workflows.

Required workflows:

1. Knowledge ingestion workflow
2. Knowledge-base QA workflow
3. Learning path generation workflow
4. Lesson generation workflow
5. Quiz generation workflow
6. Answer evaluation workflow
7. Mastery update workflow

Do not implement all workflows at once. Start with MVP workflow coverage.

## MVP Scope

The MVP must include:

1. Create, list, update, and delete knowledge bases
2. Upload PDF, Markdown, TXT, or URL source into a knowledge base
3. Parse and chunk source content
4. Store chunks in PostgreSQL with pgvector embeddings
5. Ask questions against one selected knowledge base
6. Generate a learning path from selected knowledge base content
7. Generate lessons for each learning path node
8. Generate quizzes for each lesson
9. Evaluate quiz answers
10. Track basic learning progress

## Initial Data Model

Core entities:

- User
- KnowledgeBase
- Source
- DocumentChunk
- LearningGoal
- LearningPath
- LearningPathNode
- Lesson
- Quiz
- QuizQuestion
- QuizAttempt
- MasteryRecord
- AgentRun

## Coding Rules

- Keep services small and focused.
- Do not place business logic directly in routers.
- Use Pydantic schemas for API input/output.
- Use async SQLAlchemy patterns consistently.
- Add Alembic migrations for schema changes.
- Prefer explicit names over clever abstractions.
- Do not introduce unnecessary microservices.
- Keep frontend components modular.
- Keep prompt templates versioned and readable.
- Every Agent workflow should have a clear input schema and output schema.
- Do not hardcode API keys.
- Keep generated learning artifacts traceable to source chunks when possible.
- Embedding service must support provider abstraction.
- Default embedding provider should be DashScope / Qwen text-embedding-v3.
- The pgvector column dimension must match `EMBEDDING_DIMENSION` (legacy alias: `EMBEDDING_DIMENSIONS`).
- Do not hardcode embedding dimensions in retrieval code.

## Testing Rules

Backend:

- Use pytest.
- Add unit tests for services.
- Add API tests for important endpoints.
- Add at least one test for each LangGraph workflow once implemented.

Frontend:

- Keep components typed.
- Add basic smoke tests if a test setup exists.
- Do not block MVP progress on perfect frontend test coverage.

## Local Development Commands

Backend:

```bash
cd backend
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Docker:

```bash
docker-compose up -d
```

Database migration:

```bash
cd backend
alembic revision --autogenerate -m "message"
alembic upgrade head
```

## Environment Variables

Use `.env.example` as the source of truth.

Required environment variables should include:

- DATABASE_URL
- REDIS_URL
- OBJECT_STORAGE_ENDPOINT
- OBJECT_STORAGE_ACCESS_KEY
- OBJECT_STORAGE_SECRET_KEY
- LLM_PROVIDER
- LLM_API_KEY
- LLM_BASE_URL
- LLM_MODEL
- EMBEDDING_PROVIDER
- EMBEDDING_API_KEY
- EMBEDDING_BASE_URL
- EMBEDDING_MODEL
- EMBEDDING_DIMENSION
- EMBEDDING_BATCH_SIZE

Deprecated compatibility aliases (do not use for new setups):

- OPENAI_API_KEY
- OPENAI_BASE_URL
- CHAT_MODEL
- DASHSCOPE_API_KEY
- EMBEDDING_DIMENSIONS

## Documentation Rules

When adding a major feature, update the relevant document in `docs/`.

Important docs:

- `PRODUCT_REQUIREMENTS.md`
- `ARCHITECTURE.md`
- `docs/DATA_MODEL.md`
- `docs/AGENT_WORKFLOWS.md`
- `docs/API_CONTRACT.md`
- `docs/EVAL_PLAN.md`

## Implementation Strategy

Build in phases.

Phase 1:

- Project scaffold
- Docker Compose
- Backend base app
- Frontend base app
- Database models
- Knowledge base CRUD

Phase 2:

- Source upload
- Document parsing
- Chunking
- Embedding
- Retrieval

Phase 3:

- Knowledge-base QA
- Source citations

Phase 4:

- Learning path generation with LangGraph

Phase 5:

- Lesson and quiz generation

Phase 6:

- Answer evaluation and mastery tracking

Phase 7:

- Evaluation, tracing, and portfolio polish

## Important Constraint

Prefer a clean MVP over a large unfinished system.

Every feature should support the core portfolio story:

Multi-knowledge-base Agentic RAG system that generates personalized learning paths and tracks learning progress.


## Reference Project

The old project is stored under:

`reference/researchflow-agent/`

It is provided only as engineering reference.

Codex may inspect it for:

- Docker Compose setup
- FastAPI project structure
- SQLAlchemy async patterns
- pgvector usage
- document ingestion logic
- retrieval logic
- LangGraph workflow examples
- frontend setup patterns

Codex must not directly migrate the old product model.

Do not copy old ResearchFlow business concepts such as:

- research task
- structured report
- compare_report
- project_plan
- task_breakdown
- follow-up refinement
- legacy chat
- memory endpoint

The new product model is LearnFlow Agent:

- knowledge base
- source
- document chunk
- learning goal
- learning path
- lesson
- quiz
- quiz attempt
- mastery record
- agent run
