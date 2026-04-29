# Backend (FastAPI)

This is the LearnFlow Agent backend scaffold.

## Run locally

```bash
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health endpoint:

- `GET http://localhost:8000/health`

## Environment Variables (Canonical)

Backend runtime env file is:

- `backend/.env`

Primary provider defaults (Phase 1):

- `LLM_PROVIDER=qwen`
- `LLM_MODEL=qwen3-max`
- `EMBEDDING_PROVIDER=qwen`
- `EMBEDDING_MODEL=text-embedding-v3`
- `LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1`
- `EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1`

Canonical key fields:

- `LLM_API_KEY=...`
- `EMBEDDING_API_KEY=...`

Deprecated compatibility aliases:

- `OPENAI_API_KEY` -> `LLM_API_KEY`
- `OPENAI_BASE_URL` -> `LLM_BASE_URL`
- `CHAT_MODEL` -> `LLM_MODEL`
- `DASHSCOPE_API_KEY` -> `EMBEDDING_API_KEY`
- `EMBEDDING_DIMENSIONS` -> `EMBEDDING_DIMENSION`

OpenAI migration:

- Keep canonical variable names.
- Switch base URL/model/key values only.

Security note:

- Keep `.env.example` as placeholders only.
- If a key was ever exposed, rotate/revoke it immediately.

## Real Integration Test

A real end-to-end integration test is available at:

- `backend/tests/integration/test_real_e2e_flow.py`

It calls running backend HTTP endpoints and real embedding/LLM providers.

Run command:

```bash
set RUN_REAL_INTEGRATION_TESTS=1
set E2E_BASE_URL=http://localhost:8000
python -m pytest -q tests/integration/test_real_e2e_flow.py
```

Required environment variables for this real integration test:

- `DATABASE_URL`
- `REDIS_URL`
- `OBJECT_STORAGE_ENDPOINT`
- `OBJECT_STORAGE_BUCKET`
- `OBJECT_STORAGE_ACCESS_KEY`
- `OBJECT_STORAGE_SECRET_KEY`
- `EMBEDDING_PROVIDER`
- `EMBEDDING_BASE_URL`
- `EMBEDDING_MODEL`
- `EMBEDDING_DIMENSION`
- `EMBEDDING_API_KEY` or `DASHSCOPE_API_KEY`
- `LLM_PROVIDER`
- `LLM_BASE_URL`
- `LLM_MODEL`
- `LLM_API_KEY` or `OPENAI_API_KEY`

## Backend Quality Gates

```bash
python -m pip install ruff==0.15.12 mypy==1.10.0
python -m ruff check app tests
python -m mypy app
python -m pytest -q
```
