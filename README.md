# Codebase Agent POC

A proof-of-concept web application that lets users ask natural-language questions about a codebase and receive grounded, evidence-backed answers from an AI agent. The agent iteratively investigates using search and code retrieval tools, then produces answers with code references and optional Mermaid diagrams.

Built as a **demo/POC** — designed to impress stakeholders, not for production use.

![Stack](https://img.shields.io/badge/Next.js_15-black?logo=next.js) ![Stack](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) ![Stack](https://img.shields.io/badge/LangGraph-blue) ![Stack](https://img.shields.io/badge/CopilotKit-purple) ![Stack](https://img.shields.io/badge/PostgreSQL_17-336791?logo=postgresql&logoColor=white) ![Stack](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

## What it does

1. User asks a question like *"Where is authentication handled?"* or *"How does the order creation flow work?"*
2. The agent creates an investigation plan
3. It calls tools (semantic search, file retrieval, symbol lookup) to gather evidence from the codebase
4. It produces a grounded answer with code references, tables, and Mermaid diagrams
5. The answer streams smoothly into a polished dark-themed chat UI

## Current state

This is a working POC with a **mock codebase** (a fictional "ShopFast" e-commerce platform with 5 microservices). The mock RAG API serves realistic search results, file contents, and symbol references — no real RAG infrastructure required.

**What works:**
- Full agent investigation loop (plan → investigate → decide → answer)
- 4 codebase tools: `semantic_search`, `get_file`, `get_symbol`, `get_symbol_references`
- Streaming chat with smooth token animation (FlowToken)
- Mermaid diagram generation and inline rendering
- Dark-themed UI with loading indicators
- Thread/message/artifact persistence (PostgreSQL)
- CRUD API for threads, messages, and artifacts
- Docker Compose with 4 services (frontend, backend, mock-rag, postgres)
- 17 passing backend tests

**What's not done:**
- No real RAG service integration (mock only)
- No conversation persistence in the chat UI (threads API exists but isn't wired to CopilotKit)
- No authentication/authorization
- No production hardening

## Quick start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- An API key from [OpenAI](https://platform.openai.com/), [OpenRouter](https://openrouter.ai/), or any OpenAI-compatible provider

### Setup

```bash
# Clone the repo
git clone <repo-url>
cd codebase-agent-poc

# Create your .env file
cp .env.example .env
```

Edit `.env` and set your LLM provider credentials:

```bash
# For OpenAI:
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-4.1

# For OpenRouter:
OPENAI_API_KEY=sk-or-your-key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=openai/gpt-4.1
```

### Run

```bash
docker compose up --build
```

Wait for all 4 services to start (takes ~60s on first build), then:

- **Chat UI:** [http://localhost:3000](http://localhost:3000)
- **Backend API:** [http://localhost:8000](http://localhost:8000)
- **API docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Mock RAG API:** [http://localhost:9000](http://localhost:9000)

### Run database migrations

On first start (or after model changes):

```bash
docker compose exec backend alembic upgrade head
```

### Try it

Open [http://localhost:3000](http://localhost:3000) and ask:

- *"Where is authentication handled?"*
- *"How does the order creation flow work?"*
- *"What calls the request_payment function?"*

## Architecture

```
┌──────────────────────────────────────────┐
│           Browser (:3000)                │
│        CopilotChat + FlowToken           │
│        Mermaid diagram rendering         │
└────────────────┬─────────────────────────┘
                 │ POST /api/copilotkit
┌────────────────▼─────────────────────────┐
│        Next.js API Route                 │
│   CopilotRuntime + LangGraphHttpAgent    │
└────────────────┬─────────────────────────┘
                 │ proxies to backend
┌────────────────▼─────────────────────────┐
│        FastAPI Backend (:8000)            │
│   AG-UI endpoint + LangGraph Agent       │
│                                          │
│   plan → investigate → decide → answer   │
│              ↓                           │
│         ToolNode (semantic_search,       │
│          get_file, get_symbol,           │
│          get_symbol_references)          │
└──────┬───────────────────┬───────────────┘
       │                   │
┌──────▼──────┐    ┌───────▼───────┐
│ PostgreSQL  │    │  Mock RAG API │
│   (:5432)   │    │    (:9000)    │
│  threads,   │    │  ShopFast     │
│  messages,  │    │  mock data    │
│  artifacts  │    │               │
└─────────────┘    └───────────────┘
```

### Services

| Service | Tech | Port | Purpose |
|---------|------|------|---------|
| **frontend** | Next.js 15, CopilotKit, Tailwind v4 | 3000 | Chat UI with streaming, Mermaid rendering |
| **backend** | FastAPI, LangGraph, CopilotKit SDK | 8000 | Agent orchestration, API, persistence |
| **mock-rag** | FastAPI | 9000 | Mock codebase search/retrieval for demos |
| **postgres** | PostgreSQL 17 | 5432 | Thread/message/artifact storage |

## Documentation

| Document | Description |
|----------|-------------|
| [`CLAUDE.md`](CLAUDE.md) | Commands, architecture, and conventions for AI-assisted development |
| [`project_spec.md`](project_spec.md) | Full product specification with requirements and acceptance criteria |
| [`project_structure_and_stack.md`](project_structure_and_stack.md) | Stack choices, repo structure, and design rationale |
| [`docs/plans/`](docs/plans/) | Implementation plans for each development phase |

## Development

### Backend tests

```bash
cd apps/backend
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Tests use in-memory SQLite — no Docker or Postgres needed.

### Linting and type checking

```bash
cd apps/backend
ruff format . && ruff check --fix .    # formatting + linting
uv run pyright                          # type checking
```

Pre-commit hooks run these automatically on commit.

### Rebuild a single service

```bash
docker compose up --build -d backend    # or: frontend, mock-rag
```

> **Note:** If you have `OPENAI_API_KEY` set in your shell environment, it will override the value in `.env`. Pass it explicitly if needed:
> ```bash
> OPENAI_API_KEY=sk-your-key docker compose up --build -d backend
> ```

### Alembic migrations

```bash
# Generate a new migration (needs running Postgres):
docker compose up -d postgres
cd apps/backend
DATABASE_URL=postgresql+psycopg://app:change-me@localhost:5432/codebase_agent \
  alembic revision --autogenerate -m "description"

# Apply migrations:
docker compose exec backend alembic upgrade head
```

## Connecting a real RAG service

The mock RAG API can be replaced with a real code intelligence service. The backend calls these endpoints on `RAG_API_BASE_URL`:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/search` | POST | Semantic code search |
| `/api/files` | GET | File content retrieval |
| `/api/symbols` | POST | Symbol definition lookup |
| `/api/symbol-references` | POST | Find symbol references |

Set `RAG_API_BASE_URL` in `.env` to point to your real service and remove the `mock-rag` dependency from `compose.yml`.

## License

Internal POC — not licensed for external use.
