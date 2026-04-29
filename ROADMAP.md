# Roadmap

## Phase 1: Project Scaffold

Goal:

Set up the monorepo foundation.

Deliverables:

- Next.js frontend
- FastAPI backend
- Docker Compose
- PostgreSQL with pgvector
- Redis
- MinIO
- Basic health check
- Basic landing page

## Phase 2: Knowledge Base Core

Goal:

Allow users to create and manage knowledge bases.

Deliverables:

- Knowledge base CRUD
- Source model
- Basic user model
- API schemas
- Alembic migrations
- Frontend dashboard

## Phase 3: Source Ingestion

Goal:

Allow users to upload materials into a knowledge base.

Deliverables:

- File upload
- MinIO storage
- Source status tracking
- TXT parser
- Markdown parser
- PDF parser
- Chunking service

## Phase 4: Embeddings and Retrieval

Goal:

Enable knowledge-base scoped retrieval.

Deliverables:

- Embedding service
- pgvector storage
- Similarity search
- Retrieval filtered by knowledge_base_id
- Source citation metadata

## Phase 5: Knowledge Base QA

Goal:

Allow users to ask questions grounded in selected knowledge base content.

Deliverables:

- LangGraph QA workflow
- Retrieval node
- Answer generation node
- Citation formatter
- AgentRun persistence
- Chat UI

## Phase 6: Learning Path Generation

Goal:

Generate structured learning paths from knowledge base content and user goals.

Deliverables:

- LearningGoal model
- LearningPath model
- LearningPathNode model
- LangGraph learning path workflow
- Learning path visualization UI

## Phase 7: Lessons and Quizzes

Goal:

Turn learning path nodes into interactive learning units.

Deliverables:

- Lesson generation workflow
- Quiz generation workflow
- Lesson reader UI
- Quiz UI
- QuizAttempt model

## Phase 8: Mastery Tracking

Goal:

Track user understanding and recommend next actions.

Deliverables:

- MasteryRecord model
- Answer evaluation workflow
- Progress dashboard
- Weak concept detection
- Review recommendation

## Phase 9: Evaluation and Observability

Goal:

Make the project portfolio-ready.

Deliverables:

- RAG evaluation with Ragas
- Prompt regression tests with promptfoo
- Agent tracing with LangSmith or Phoenix
- Seed demo dataset
- Demo script
- Architecture diagram