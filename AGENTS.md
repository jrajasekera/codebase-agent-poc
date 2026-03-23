# AGENTS.md

This file gives repo-specific guidance to coding agents working in this repository.

## Project Snapshot

This is a proof-of-concept web app where users ask natural-language questions about a
codebase and get evidence-backed answers from a LangGraph agent using RAG-style tools.

The product goal matters when making tradeoffs:

- Frontend: polished, demo-ready, and easy for stakeholders to understand
- Backend: boring, predictable, and easy to reason about
- Agent behavior: grounded in tool evidence, not clever but opaque prompting
- Scope: POC quality, not production hardening unless explicitly requested

## Working Rules

When editing this repo:

1. Preserve the current vertical slice before expanding scope.
2. Prefer small, targeted changes over architectural rewrites.
3. Keep the agent loop inspectable; visible investigation is part of the product.
4. Do not add production-only complexity unless the task explicitly asks for it.
5. Verify the layer you changed with the narrowest meaningful check, then broaden if needed.

## Where To Look First

Use these entry points to avoid wandering:

- Chat UI: `apps/frontend/src/app/chat/page.tsx`
- CopilotKit proxy route: `apps/frontend/src/app/api/copilotkit/route.ts`
- Main backend app wiring: `apps/backend/app/main.py`
- Agent graph assembly: `apps/backend/app/agent/graph.py`
- Agent nodes: `apps/backend/app/agent/nodes/`
- Agent state schema: `apps/backend/app/agent/state.py`
- RAG tool dispatcher: `apps/backend/app/tools/__init__.py`
- Mock RAG tools: `apps/backend/app/tools/mock_rag.py`
- API routes: `apps/backend/app/api/routes/`
- Persistence models and repositories: `apps/backend/app/db/`
- Mock codebase and search data: `apps/mock-rag/data.py`

## Commands

### Run the full app

```bash
cp .env.example .env   # then set OPENAI_API_KEY and OPENAI_BASE_URL if needed
docker compose up --build
```

Services:

- frontend on `:3000`
- backend on `:8000`
- mock-rag on `:9000`
- postgres on `:5432`

### Backend tests (no Docker needed)

```bash
cd apps/backend
uv pip install -r requirements-dev.txt --python .venv/bin/python
.venv/bin/python -m pytest tests/ -v
```

Tests use in-memory SQLite with transaction rollback. Postgres is not required.

### Linting and type checking

```bash
cd apps/backend
ruff format . && ruff check --fix .
uv run pyright
```

Backend config lives in `apps/backend/pyproject.toml`:

- Python `3.12`
- line length `99`
- Ruff rules `E/F/I/UP`

### Frontend

```bash
cd apps/frontend
npm install
npm run dev
npm run build
npm run lint
```

### Alembic migrations

```bash
# Generate a migration (requires running Postgres)
docker compose up -d postgres
cd apps/backend
DATABASE_URL=postgresql+psycopg://app:change-me@localhost:5432/codebase_agent \
  alembic revision --autogenerate -m "description"

# Apply inside Docker
docker compose exec backend alembic upgrade head
```

### Rebuild a single service

```bash
docker compose up --build -d backend   # or frontend, mock-rag
```

If `OPENAI_API_KEY` is already set in your shell, it overrides `.env`. Pass it explicitly
when needed:

```bash
OPENAI_API_KEY=sk-... docker compose up --build -d backend
```

## Architecture

### Docker services

- `frontend`: Next.js 15, CopilotKit chat UI, Tailwind v4
- `backend`: FastAPI, LangGraph agent, CopilotKit AG-UI endpoint
- `mock-rag`: FastAPI serving a fictional "ShopFast" codebase for demos
- `postgres`: thread, message, and artifact persistence

### Request path

```text
Browser
  -> Next.js /api/copilotkit
  -> FastAPI /api/copilotkit
  -> LangGraph agent
  -> RAG tools
  -> mock-rag API
```

Important integration detail:

- `BACKEND_INTERNAL_URL=http://backend:8000` is for server-side use inside Docker.
- Do not replace it with a browser-facing URL when editing the Next.js proxy route.

### Agent graph flow

```text
START
  -> plan
  -> investigate
  -> tools? -> ToolNode -> collect_evidence -> decide
  -> no tools -> decide
  -> CONTINUE -> investigate
  -> ANSWER -> answer
  -> END
```

Current node responsibilities:

- `plan`: extracts the question and creates an investigation plan with the model
- `investigate`: calls the model with bound tools and may emit tool calls
- `ToolNode`: executes tools and returns `ToolMessage`s
- `collect_evidence`: converts tool output into append-only evidence records
- `decide`: heuristic decision node, not an LLM node
- `answer`: produces the grounded answer and extracts Mermaid artifacts

## Critical Invariants

These are easy to break accidentally:

- Keep `decide` rule-based unless the task explicitly changes streaming behavior.
  The current approach prevents `CONTINUE` or `ANSWER` control text from leaking into
  the CopilotKit chat stream.
- Keep `MemorySaver` as the graph checkpointer unless you are intentionally changing
  AG-UI compatibility.
- In agent nodes, read state with `state.get("field", default)` rather than
  `state["field"]`. CopilotKit may omit fields during initialization.
- The mock RAG service is keyword-driven, not semantic. Do not overfit prompts or tests
  to capabilities it does not have.
- Mermaid artifacts are extracted from answer text. If you change answer generation,
  preserve artifact extraction behavior unless the task says otherwise.

## Environment Notes

Backend settings are defined in `apps/backend/app/config.py`. Common variables:

- `DATABASE_URL`
- `CORS_ALLOW_ORIGINS`
- `RAG_PROVIDER` (which tool set to load: `mock`, or a future real provider)
- `RAG_API_BASE_URL`
- `LLM_PROVIDER`
- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_BASE_URL`
- `LANGSMITH_TRACING`
- `LANGSMITH_API_KEY`
- `LANGSMITH_PROJECT`

The backend supports OpenAI-compatible providers through `OPENAI_BASE_URL`.
Google support is also present via `LLM_PROVIDER=google` and ADC credentials.

## Testing Guidance

Match verification to the change:

- Backend logic, nodes, repositories, or routes: run `pytest` in `apps/backend`
- Backend formatting or typing changes: run `ruff format`, `ruff check`, and `pyright`
- Frontend UI changes: run `npm run lint`
- Frontend route or build-time changes: run `npm run build`
- Compose or env wiring changes: prefer `docker compose up --build` for the affected service

Testing details worth knowing:

- `apps/backend/tests/conftest.py` uses in-memory SQLite with `StaticPool`
- Foreign keys are enabled with `PRAGMA foreign_keys=ON`
- Tests use transaction rollback for isolation
- Agent tests use fake models and fake tools instead of live LLM calls

## Style And Conventions

- Python: Ruff + Pyright, Python 3.12+
- Frontend: TypeScript strict, ESLint, Tailwind v4
- Frontend imports: `@/` maps to `src/`
- SQLAlchemy models use 2.0-style `mapped_column`
- Pydantic schemas use `model_config = {"from_attributes": True}`

When making product decisions:

- Favor visible investigation steps over hidden automation
- Favor crisp, grounded answers over elaborate agent behavior
- Favor polished demo UX over generic placeholder UI
- Favor simple backend control flow over abstraction-heavy orchestration

## Repo Reality Check

This repo is intentionally a demo:

- It uses a fictional "ShopFast" codebase in `apps/mock-rag/data.py`
- The RAG layer is mocked
- Thread and artifact persistence exist, but not every UI path is fully wired
- Authentication and production hardening are out of scope by default

Do not "fix" those constraints unless the user explicitly asks you to extend the POC.
