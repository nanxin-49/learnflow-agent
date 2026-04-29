# Codex Task Plan

## Task 1: Scaffold the monorepo

Create:

- frontend Next.js app
- backend FastAPI app
- docker-compose.yml
- .env.example
- basic README files

Acceptance criteria:

- `docker-compose up -d` starts postgres, redis, and minio
- backend health endpoint works
- frontend home page works

## Task 2: Add database models and migrations

Implement models:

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

Acceptance criteria:

- Alembic migration exists
- Tables are created successfully
- Model imports do not crash

## Task 3: Implement knowledge base CRUD

Endpoints:

- POST /api/knowledge-bases
- GET /api/knowledge-bases
- GET /api/knowledge-bases/{id}
- PATCH /api/knowledge-bases/{id}
- DELETE /api/knowledge-bases/{id}

Acceptance criteria:

- CRUD works
- API schemas are typed
- Basic tests pass

## Task 4: Implement source upload

Endpoints:

- POST /api/knowledge-bases/{id}/sources/upload
- GET /api/knowledge-bases/{id}/sources
- DELETE /api/sources/{id}

Acceptance criteria:

- File is uploaded to MinIO
- Source record is created
- Source status is tracked

## Task 5: Implement document parsing and chunking

Support:

- TXT
- Markdown
- PDF

Acceptance criteria:

- Source can be parsed
- Chunks are saved
- Chunk metadata includes source_id and order

## Task 6: Implement embeddings and retrieval

Use Qwen `text-embedding-v4` through DashScope OpenAI-compatible API as the default embedding model.

Environment variables:

- DASHSCOPE_API_KEY
- EMBEDDING_PROVIDER
- EMBEDDING_BASE_URL
- EMBEDDING_MODEL
- EMBEDDING_DIMENSIONS
- EMBEDDING_BATCH_SIZE

Acceptance criteria:

- Chunks have embeddings
- Embedding service reads provider, model, base URL, dimension, and batch size from environment variables
- pgvector column dimension matches `EMBEDDING_DIMENSIONS`
- Retrieval filters by knowledge_base_id
- Retrieval returns top relevant chunks
- Embedding implementation does not hardcode OpenAI-only assumptions

## Task 7: Implement knowledge-base QA workflow

Use LangGraph.

Acceptance criteria:

- User can ask a question against a knowledge base
- Answer uses retrieved chunks
- Citations are returned

## Task 8: Implement learning path generation

Use LangGraph.

Acceptance criteria:

- User submits learning goal
- System generates learning path
- Learning path nodes are saved

## Task 9: Implement lesson generation

Acceptance criteria:

- User opens a path node
- System generates lesson content
- Lesson includes citations

## Task 10: Implement quiz and answer evaluation

Acceptance criteria:

- Quiz is generated from lesson
- User submits answers
- System returns score and feedback
- Mastery record is updated