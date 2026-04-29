# ResearchFlow Agent

ResearchFlow Agent is a small, task-oriented agent project for technical research.
It helps move from:

```text
problem -> materials -> analysis -> structured result -> follow-up refinement
```

The project is intentionally focused. It is not a generic chatbot, learning path
planner, large knowledge management app, or multi-agent playground.

## What It Does

- Create research tasks with a title, description, task type, constraints, and status.
- Ingest selected knowledge sources for a task:
  - local files: `.pdf`, `.docx`, `.txt`, `.md`
  - URLs
  - GitHub repositories in docs/config-first mode
- Manage a source pool per task and choose which sources are included in retrieval.
- Retrieve only from selected sources for the current task.
- Generate structured reports:
  - `compare_report`
  - `project_plan`
  - `task_breakdown`
- Persist reports and follow-up messages for iterative refinement.

## Architecture

```text
frontend/   Next.js App Router UI
backend/    FastAPI service, SQLAlchemy async models, pgvector chunks
docs/       Product scope and source policy notes
```

Normal CRUD, ingestion, and persistence live in service/router layers. LangGraph is
used only for the core report and follow-up workflows in `backend/services/research_graph.py`.

## Source Policy

GitHub repositories are treated as technical knowledge sources, not default full-repo
embedding targets.

Default GitHub import prioritizes:

- `README.md`
- `docs/**/*.md`
- `CONTRIBUTING.md`
- `ARCHITECTURE.md`
- `package.json`
- `requirements.txt`
- `pyproject.toml`
- `docker-compose.yml`

Optional user-selected paths can be added for limited code review context. The importer
excludes dependency folders, build outputs, generated artifacts, binary assets, and huge
lockfiles by default.

## Local Development

### Database

From the repository root:

```bash
docker-compose up -d
```

The default database URL is:

```text
postgresql://postgres:postgres@localhost:5432/knowledge_assistant
```

Keep `DATABASE_URL` consistent with your local Postgres database.

### Backend

From `backend/`:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Alternate run:

```bash
python main.py
```

The API runs at `http://localhost:8000`.

### Frontend

From `frontend/`:

```bash
npm install
npm run dev
```

The app runs at `http://localhost:3000` and talks to the backend through
`NEXT_PUBLIC_API_URL` or `http://localhost:8000` by default.

## Demo Flow

1. Open the dashboard.
2. Create a research task.
3. Upload a local `.txt`, `.md`, `.pdf`, or `.docx` file.
4. Import a technical article URL.
5. Import a GitHub repository.
6. Select the sources that should be in scope.
7. Generate a structured report.
8. Ask a follow-up question against the task and prior report.

## API Overview

Task endpoints:

- `POST /api/tasks`
- `GET /api/tasks`
- `GET /api/tasks/{task_id}`
- `PATCH /api/tasks/{task_id}`
- `DELETE /api/tasks/{task_id}`

Source endpoints:

- `POST /api/tasks/{task_id}/sources/upload`
- `POST /api/tasks/{task_id}/sources/url`
- `POST /api/tasks/{task_id}/sources/github`
- `GET /api/tasks/{task_id}/sources`
- `PATCH /api/tasks/{task_id}/sources/{source_id}`
- `DELETE /api/tasks/{task_id}/sources/{source_id}`

Report endpoints:

- `POST /api/tasks/{task_id}/reports/generate`
- `GET /api/tasks/{task_id}/reports`
- `GET /api/tasks/{task_id}/reports/{report_id}`

Follow-up endpoints:

- `POST /api/tasks/{task_id}/followups`
- `GET /api/tasks/{task_id}/followups`

Legacy chat, document, conversation, and memory endpoints still exist during the product
transition, but they are no longer the primary product path.

## Validation Status

Frontend:

- Lint command: `npm run lint`
- There is currently no frontend test script.

Backend:

- `pytest` and `pytest-asyncio` are listed in `backend/requirements.txt`.
- No backend tests are currently checked in.
- For syntax-only validation in restricted environments, prefer an AST parse script instead
  of `python -m compileall` because bytecode cache writes may be blocked.

## Current Limitations

- URL extraction is intentionally lightweight and does not run a browser renderer.
- GitHub import supports public repositories first; private repositories require `GITHUB_TOKEN`.
- Embeddings are best-effort during ingestion. If embeddings are unavailable, scoped retrieval
  falls back to keyword scoring so the demo flow remains usable.
- There is no migration layer yet; new tables are created through SQLAlchemy metadata on startup.
