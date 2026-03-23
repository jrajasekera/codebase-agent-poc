# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

A POC web app where users ask natural-language questions about a codebase and get evidence-backed answers from a LangGraph agent that investigates using RAG tools. Built for stakeholder demos — the frontend should look polished, the backend should be boring and reliable.

## Commands

### Run the full app
```bash
cp .env.example .env   # then set OPENAI_API_KEY and OPENAI_BASE_URL
docker compose up --build
```
Services: frontend (:3000), backend (:8000), mock-rag (:9000), postgres (:5432)

### Backend tests (no Docker needed)
```bash
cd apps/backend
uv pip install -r requirements-dev.txt --python .venv/bin/python
.venv/bin/python -m pytest tests/ -v
```
Tests use in-memory SQLite with transaction rollback — no Postgres required.

### Linting and type checking
```bash
cd apps/backend
ruff format . && ruff check --fix .
uv run pyright
```
Pre-commit hooks run ruff + pyright automatically. Config: `pyproject.toml` (Python 3.12, line length 99, rules E/F/I/UP).

### Alembic migrations
```bash
# Generate (needs running Postgres — use Docker):
docker compose up -d postgres
cd apps/backend && DATABASE_URL=postgresql+psycopg://app:change-me@localhost:5432/codebase_agent alembic revision --autogenerate -m "description"

# Apply inside Docker:
docker compose exec backend alembic upgrade head
```

### Frontend
```bash
cd apps/frontend
npm install && npm run dev    # dev server with turbopack
npm run build                 # production build (standalone output)
npm run lint                  # eslint
```

### Rebuild a single service
```bash
docker compose up --build -d backend   # or frontend, mock-rag
```
Note: host `OPENAI_API_KEY` env var overrides `.env` file. Pass explicitly if needed:
```bash
OPENAI_API_KEY=sk-... docker compose up --build -d backend
```

## Architecture

### Four Docker services
- **frontend** — Next.js 15, CopilotKit chat UI, Tailwind v4
- **backend** — FastAPI, LangGraph agent, CopilotKit AG-UI endpoint
- **mock-rag** — FastAPI serving fake "ShopFast" e-commerce codebase for demos
- **postgres** — Thread/message/artifact persistence

### Agent flow (LangGraph StateGraph)
```
START → plan → investigate → [has tool_calls? → ToolNode → collect_evidence → decide]
                              [no tool_calls  → decide]
        decide → [CONTINUE → investigate] or [ANSWER → answer → END]
```
- **plan**: Extracts question from messages, generates investigation plan (LLM call)
- **investigate**: Calls LLM with tools bound, returns AIMessage with potential tool_calls
- **ToolNode**: LangGraph prebuilt — executes tools, creates ToolMessages
- **collect_evidence**: Extracts tool name/args/result from ToolMessages into evidence list
- **decide**: Heuristic rules (NOT LLM) — answers after 2+ evidence items or 3 iterations
- **answer**: Generates grounded answer, extracts Mermaid diagrams via regex, strips them from answer text

The decide node is rule-based to prevent "CONTINUE"/"ANSWER" text from leaking into CopilotKit's chat stream.

### CopilotKit integration path
```
Browser → Next.js /api/copilotkit (CopilotRuntime + LangGraphHttpAgent proxy)
       → FastAPI /api/copilotkit (ag-ui-langgraph endpoint)
       → LangGraph agent (plan/investigate/decide/answer)
       → RAG tools → mock-rag API
```
The Next.js API route proxies to the backend. `BACKEND_INTERNAL_URL=http://backend:8000` is used inside Docker (server-side), not the browser-accessible URL.

### Key integration points
- `apps/backend/app/main.py` — Wires FastAPI routes + CopilotKit AG-UI endpoint
- `apps/backend/app/agent/graph.py` — `build_graph()` compiles the agent; uses `MemorySaver` checkpointer (required by AG-UI)
- `apps/frontend/src/app/api/copilotkit/route.ts` — Proxy using `LangGraphHttpAgent` from `@copilotkit/runtime/langgraph`
- `apps/frontend/src/app/chat/page.tsx` — Main UI; uses `<CopilotChat>` with custom `AssistantMessage={SmoothMessage}`

### OpenRouter / custom LLM provider support
Set `OPENAI_BASE_URL` to any OpenAI-compatible endpoint. The backend passes it to `ChatOpenAI(base_url=...)`.

### RAG tool provider
RAG tools are loaded via `apps/backend/app/tools/__init__.py`, which reads `RAG_PROVIDER` from config. Set `RAG_PROVIDER=mock` (default) to use the built-in mock-rag HTTP tools. To add a new provider, create a module in `app/tools/` with a `get_tools()` function returning LangChain `@tool` functions, then add a branch in the dispatcher.

### Mock RAG data
`apps/mock-rag/data.py` contains a fictional "ShopFast" e-commerce codebase with 11 files, 14 symbols, and reference maps across 5 microservices (auth, gateway, products, orders, payments). Keyword search, not semantic.

## Testing

- **conftest.py** uses in-memory SQLite with `StaticPool` + `PRAGMA foreign_keys=ON`
- Each test gets a transaction that rolls back — complete isolation without table recreation
- `client` fixture overrides `get_db` dependency so route tests use the test DB
- Agent tests use `FakeModel`/`FakeModelWithTools` classes with predetermined responses
- Health tests don't use any fixtures — they work standalone

## Style / conventions

- **Python**: ruff (E/F/I/UP rules), pyright basic mode, Python 3.12+
- **Frontend**: Tailwind v4 (`@import "tailwindcss"`), TypeScript strict, ESLint
- **Imports**: `@/` alias maps to `src/` in frontend
- **DB models**: SQLAlchemy 2.0 `mapped_column` style with `Uuid` and `JSON` types (portable across PostgreSQL and SQLite)
- **Schemas**: Pydantic v2 with `model_config = {"from_attributes": True}`
- **Agent state fields**: Use `.get("field", default)` not `state["field"]` — CopilotKit may not initialize all fields
