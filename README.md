# LearnFlow Agent

LearnFlow Agent is an AI-powered learning knowledge-base application for self-learners.

Users can create knowledge bases, upload learning materials, ask questions grounded in those materials, and generate personalized Duolingo-like learning paths.

## Product Goal

Help users move from:

```text
materials -> knowledge base -> learning goal -> learning path -> lesson -> quiz -> mastery tracking
```

## Target Users

Self-learners studying new technical topics, especially users preparing for AI engineering or Agent developer roles.

Example use cases:

- Learn LangGraph from uploaded docs and tutorials
- Build a RAG learning path from PDFs and articles
- Turn scattered notes into a structured course
- Practice with AI-generated quizzes based on source materials

## Core Features

- Multiple knowledge bases
- File and URL ingestion
- RAG-based knowledge-base QA
- Source-grounded answers with citations
- AI-generated learning paths
- Lesson generation
- Quiz generation
- Answer evaluation
- Mastery tracking
- Learning progress dashboard

## Tech Stack

Frontend:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- TanStack Query
- Zustand

Backend:

- FastAPI
- Python
- SQLAlchemy async
- PostgreSQL
- pgvector
- Redis
- MinIO
- LangGraph
- LlamaIndex or LangChain retriever layer
- Qwen text-embedding-v3 via DashScope OpenAI-compatible API

Evaluation and Observability:

- Ragas
- promptfoo
- LangSmith or Phoenix

## Local Development

Detailed setup guide:

- `docs/dev-setup.md`
- `docs/frontend-guide.md` (frontend edit map and safe change checklist)

Start infrastructure:

```bash
docker-compose up -d
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Backend:

```bash
cd backend
python3.12 -m venv .venv312
source .venv312/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

On Windows:

```bash
cd backend
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

One-click bootstrap (Windows PowerShell):

```powershell
.\scripts\dev-oneclick.ps1
```

Run with real integration test:

```powershell
.\scripts\dev-oneclick.ps1 -RunIntegration
```

API key placement:

- Paste API keys into `backend/.env` (if missing, run script once and it will create it from `.env.example`).
- Preferred fields:
  - `LLM_API_KEY=...`
  - `EMBEDDING_API_KEY=...`
- Backward-compatible fallback fields:
  - `OPENAI_API_KEY=...`
  - `DASHSCOPE_API_KEY=...`
- Do not place secrets in `NEXT_PUBLIC_*` variables.
- If any key was previously exposed, rotate/revoke it immediately.

Canonical env variables:

| Variable | Required | Purpose | Example | Phase |
| --- | --- | --- | --- | --- |
| `LLM_PROVIDER` | Yes | Select chat provider implementation | `qwen` | Phase 1/2 |
| `LLM_API_KEY` | Yes | API key for LLM calls | `your_dashscope_api_key` | Phase 1/2 |
| `LLM_BASE_URL` | Yes | OpenAI-compatible chat endpoint | `https://dashscope.aliyuncs.com/compatible-mode/v1` | Phase 1/2 |
| `LLM_MODEL` | Yes | Chat model name | `qwen3-max` | Phase 1/2 |
| `LLM_TEMPERATURE` | No | Generation temperature | `0.2` | Phase 1/2 |
| `LLM_MAX_TOKENS` | No | Max tokens for generation | `800` | Phase 1/2 |
| `EMBEDDING_PROVIDER` | Yes | Select embedding provider implementation | `qwen` | Phase 1/2 |
| `EMBEDDING_API_KEY` | Yes | API key for embedding calls | `your_dashscope_api_key` | Phase 1/2 |
| `EMBEDDING_BASE_URL` | Yes | OpenAI-compatible embedding endpoint | `https://dashscope.aliyuncs.com/compatible-mode/v1` | Phase 1/2 |
| `EMBEDDING_MODEL` | Yes | Embedding model name | `text-embedding-v3` | Phase 1/2 |
| `EMBEDDING_DIMENSION` | Yes | pgvector dimension and provider output dimension | `1024` | Phase 1/2 |
| `EMBEDDING_BATCH_SIZE` | No | Batch size per embedding request | `10` | Phase 1/2 |

OpenAI migration note:

- Keep the same canonical variable names.
- Switch `LLM_BASE_URL` / `EMBEDDING_BASE_URL`, `LLM_MODEL` / `EMBEDDING_MODEL`, and API keys.
- No code changes are required for provider swap when the endpoint is OpenAI-compatible.

## Web Demo (http://localhost:3000)

After backend (`:8000`) and frontend (`:3000`) are running, open:

- `http://localhost:3000`

Use the single-page RC0 workbench and execute steps in order:

1. Create or select a knowledge base
2. Upload and select a document (or use the built-in sample upload button)
3. Process document
4. Embed document
5. Ask QA
6. Create learning goal
7. Generate learning path and select node
8. Generate lesson
9. Generate quiz and submit attempt

Frontend uses `/api/learnflow/*` as a same-origin proxy to the backend API to avoid browser CORS issues during local development.

Sample document file path:

- `frontend/public/demo/learnflow-demo-sample.md`

## Demo Troubleshooting

If you see provider auth failures (for example `invalid_api_key`, HTTP `401`, or `LLM API request failed with HTTP 401`):

1. Update keys in `backend/.env`:
   - `LLM_API_KEY` (or fallback `OPENAI_API_KEY`)
   - `EMBEDDING_API_KEY` (or fallback `DASHSCOPE_API_KEY`)
2. Restart backend (or rerun `.\scripts\dev-oneclick.ps1`).
3. Retry the failed workbench step.

If frontend cannot reach backend:

1. Confirm backend health: `http://localhost:8000/health`
2. Confirm frontend proxy target: `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`)

## Quality Checks

Backend unit/API tests:

```bash
cd backend
python -m pytest -q
```

Backend lint + type-check:

```bash
cd backend
python -m pip install ruff==0.15.12 mypy==1.10.0
python -m ruff check app tests
python -m mypy app
```

Real integration E2E test (calls real model providers):

```bash
cd backend
set RUN_REAL_INTEGRATION_TESTS=1
set E2E_BASE_URL=http://localhost:8000
python -m pytest -q tests/integration/test_real_e2e_flow.py
```

Frontend build check:

```bash
cd frontend
npm run build
```

Frontend lint + type-check:

```bash
cd frontend
npm run lint
npm run type-check
```

## CI

GitHub Actions CI workflow:

- `.github/workflows/ci.yml`

Jobs:

- Backend tests (Python 3.12): `python -m pytest -q`
- Frontend build (Node 20): `npm ci && npm run build`

The real integration test that calls live model providers is intentionally **not** run in default CI.

## Portfolio Focus

This project demonstrates:

- Agentic RAG architecture
- LangGraph workflow orchestration
- Multi-knowledge-base retrieval
- Personalized learning path generation
- LLM evaluation and observability
- Full-stack AI product engineering
