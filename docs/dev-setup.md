# Dev Setup

## 1) Start Local Infrastructure

From repository root:

```bash
docker compose up -d
```

## 2) Verify Postgres / Redis / MinIO

```bash
docker compose ps
```

Expected running services:

- `postgres` on `localhost:5432`
- `redis` on `localhost:6379`
- `minio` on `localhost:9000` (console: `9001`)

Optional direct checks:

```bash
docker exec learnflow_postgres pg_isready -U postgres
docker exec learnflow_redis redis-cli ping
curl http://localhost:9001
```

## 3) Run DB Migrations

```bash
cd backend
alembic upgrade head
```

`pgvector` extension is required and is enabled by migrations automatically.

## 4) Create Python 3.12 Virtual Environment

Windows (PowerShell):

```bash
cd backend
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS/Linux:

```bash
cd backend
python3.12 -m venv .venv312
source .venv312/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5) Start Backend

Windows (PowerShell):

```bash
cd backend
.\.venv312\Scripts\python.exe main.py --host 0.0.0.0 --port 8000
```

macOS/Linux:

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 6) Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:3000`.

## 6.1) One-Click Bootstrap (Windows PowerShell)

From repository root:

```powershell
.\scripts\dev-oneclick.ps1
```

Run with real integration E2E:

```powershell
.\scripts\dev-oneclick.ps1 -RunIntegration
```

Script behavior:

- Starts `docker compose` services
- Creates `backend/.env` from `.env.example` if missing
- Creates/uses Python 3.12 venv
- Installs backend/frontend dependencies
- Runs migrations
- Starts backend/frontend processes
- Optionally runs real integration test

## 7) Run Browser Demo

Open `http://localhost:3000` and execute the built-in MVP workbench steps:

1. Create/select knowledge base
2. Upload/select document (or use "Upload Sample Document")
3. Process document
4. Embed document
5. Ask QA
6. Create learning goal
7. Generate learning path and select node
8. Generate lesson
9. Generate quiz and submit answers

Frontend modification guide:

- `docs/frontend-guide.md`

The frontend uses `/api/learnflow/*` proxy routes that forward to `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`), so no backend CORS change is required.

Sample demo document:

- `frontend/public/demo/learnflow-demo-sample.md`

## 8) Required Environment Variables

Use `.env.example` as source of truth and create a local `.env`.

Canonical variables (recommended):

| Variable | Required | Purpose | Example |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes | PostgreSQL connection string | `postgresql+psycopg://postgres:postgres@localhost:5432/learnflow` |
| `REDIS_URL` | Yes | Redis connection string | `redis://localhost:6379/0` |
| `NEXT_PUBLIC_API_URL` | Yes | Frontend proxy target for backend API | `http://localhost:8000` |
| `OBJECT_STORAGE_ENDPOINT` | Yes | MinIO/S3 endpoint | `http://localhost:9000` |
| `OBJECT_STORAGE_BUCKET` | Yes | Object storage bucket name | `learnflow` |
| `OBJECT_STORAGE_ACCESS_KEY` | Yes | Object storage access key | `minioadmin` |
| `OBJECT_STORAGE_SECRET_KEY` | Yes | Object storage secret key | `minioadmin` |
| `DEFAULT_USER_EMAIL` | Yes | Placeholder user email before auth | `default-user@learnflow.local` |
| `DEFAULT_USER_NAME` | Yes | Placeholder user name before auth | `Default User` |
| `CHUNK_SIZE` | Yes | Character-based chunk size | `1000` |
| `CHUNK_OVERLAP` | Yes | Character overlap between chunks | `150` |
| `EMBEDDING_PROVIDER` | Yes | Embedding provider key | `qwen` |
| `EMBEDDING_API_KEY` | Yes | Embedding provider API key | `your_dashscope_api_key` |
| `EMBEDDING_BASE_URL` | Yes | OpenAI-compatible embedding endpoint | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `EMBEDDING_MODEL` | Yes | Embedding model | `text-embedding-v3` |
| `EMBEDDING_DIMENSION` | Yes | Embedding output/pgvector dimension | `1024` |
| `EMBEDDING_BATCH_SIZE` | No | Batch size for embedding requests | `10` |
| `LLM_PROVIDER` | Yes | LLM provider key | `qwen` |
| `LLM_API_KEY` | Yes | LLM provider API key | `your_dashscope_api_key` |
| `LLM_BASE_URL` | Yes | OpenAI-compatible chat endpoint | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `LLM_MODEL` | Yes | LLM model for QA/path/lesson/quiz | `qwen3-max` |
| `LLM_TEMPERATURE` | No | LLM generation temperature | `0.2` |
| `LLM_MAX_TOKENS` | No | LLM max generated tokens | `800` |

Deprecated compatibility aliases (still supported, not recommended):

- `OPENAI_API_KEY` -> use `LLM_API_KEY`
- `OPENAI_BASE_URL` -> use `LLM_BASE_URL`
- `CHAT_MODEL` -> use `LLM_MODEL`
- `DASHSCOPE_API_KEY` -> use `EMBEDDING_API_KEY`
- `EMBEDDING_DIMENSIONS` -> use `EMBEDDING_DIMENSION`

OpenAI migration path:

- Keep canonical variable names and swap values only:
  - Set `LLM_BASE_URL` / `EMBEDDING_BASE_URL` to OpenAI endpoint.
  - Set `LLM_MODEL` / `EMBEDDING_MODEL` to desired OpenAI models.
  - Set `LLM_API_KEY` / `EMBEDDING_API_KEY` to OpenAI keys.

## 9) Upload and Process a Document

Create a knowledge base:

```bash
curl -X POST http://localhost:8000/api/knowledge-bases \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Agent Learning\",\"description\":\"KB for Task 4\",\"topic\":\"AI Engineering\"}"
```

Upload a `.txt` or `.md` document:

```bash
curl -X POST "http://localhost:8000/api/knowledge-bases/{KNOWLEDGE_BASE_ID}/documents/upload" \
  -F "file=@./docs/sample.md;type=text/markdown"
```

Trigger parsing/chunking:

```bash
curl -X POST "http://localhost:8000/api/documents/{DOCUMENT_ID}/process"
```

Inspect chunks:

```bash
curl "http://localhost:8000/api/documents/{DOCUMENT_ID}/chunks"
```

## 10) Embed and Search Chunks

Trigger embedding generation for one document:

```bash
curl -X POST "http://localhost:8000/api/documents/{DOCUMENT_ID}/embed"
```

Vector search (returns chunks only, no answer generation):

```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d "{\"query\":\"What is LangGraph?\",\"top_k\":5,\"knowledge_base_id\":\"{KNOWLEDGE_BASE_ID}\"}"
```

Ask a grounded QA question (stateless endpoint):

```bash
curl -X POST "http://localhost:8000/api/qa" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"What is LangGraph used for?\",\"top_k\":5,\"knowledge_base_id\":\"{KNOWLEDGE_BASE_ID}\"}"
```

Example QA response fields:

- `answer`
- `sources` (`document_id`, `chunk_id`, `chunk_index`, `score`, optional `title`/`filename`)
- `retrieved_chunks` (retrieved context payload used for grounding)

Notes:

- QA is currently stateless (no multi-turn chat history persisted).
- Answers are grounded only on retrieved chunks from the current request context.
- QA endpoint is implemented as a minimal LangGraph workflow.

Generate a learning path from a learning goal (LangGraph workflow):

```bash
curl -X POST "http://localhost:8000/api/knowledge-bases/{KNOWLEDGE_BASE_ID}/learning-goals" \
  -H "Content-Type: application/json" \
  -d "{\"goal_text\":\"Learn Agent development in 4 weeks\",\"target_level\":\"intermediate\",\"duration_days\":28,\"background\":\"Python and FastAPI\"}"

curl -X POST "http://localhost:8000/api/learning-goals/{LEARNING_GOAL_ID}/generate-path"

curl "http://localhost:8000/api/learning-paths/{LEARNING_PATH_ID}"

curl -X POST "http://localhost:8000/api/learning-path-nodes/{LEARNING_PATH_NODE_ID}/generate-lesson"

curl "http://localhost:8000/api/lessons/{LESSON_ID}"

curl -X POST "http://localhost:8000/api/lessons/{LESSON_ID}/generate-quiz"

curl -X POST "http://localhost:8000/api/quizzes/{QUIZ_ID}/attempts" \
  -H "Content-Type: application/json" \
  -d "{\"answers\":{\"{QUESTION_ID}\":\"A\"}}"
```

## 11) Validation Commands

From repository root:

```bash
docker compose ps
```

From `backend/`:

```bash
alembic upgrade head
alembic check
python -m pip install ruff==0.15.12 mypy==1.10.0
python -m ruff check app tests
python -m mypy app
python -m pytest -q
```

Run real integration E2E (HTTP + real model providers):

```bash
set RUN_REAL_INTEGRATION_TESTS=1
set E2E_BASE_URL=http://localhost:8000
python -m pytest -q tests/integration/test_real_e2e_flow.py
```

Note:

- This integration test does not use fake providers.
- It requires valid embedding/LLM API keys and consumes provider quota.

From `frontend/`:

```bash
npm run lint
npm run type-check
npm run build
```

Note: tests use fake deterministic embeddings and do not call Qwen APIs.

## 12) Troubleshooting (Fail-Fast)

If QA or generation steps fail with provider auth errors (`401`, `invalid_api_key`):

1. Update `backend/.env`:
   - `LLM_API_KEY` or `OPENAI_API_KEY`
   - `EMBEDDING_API_KEY` or `DASHSCOPE_API_KEY`
2. Restart backend.
3. Retry from the failed step.

Real integration E2E requires valid live keys and consumes quota:

```bash
set RUN_REAL_INTEGRATION_TESTS=1
set E2E_BASE_URL=http://localhost:8000
python -m pytest -q tests/integration/test_real_e2e_flow.py
```

## 13) CI Automation

CI workflow file:

- `.github/workflows/ci.yml`

Default CI jobs:

1. Backend tests on Python 3.12 (`python -m pytest -q`)
2. Frontend build on Node 20 (`npm ci && npm run build`)
