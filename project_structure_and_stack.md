For this POC, I’d make it a **3-service Compose app**: `frontend`, `backend`, and `postgres`, with the **MCP wrapper embedded in the backend** for now. That fits Docker Compose’s intended use for multi-container apps, keeps the frontend and backend independently deployable, uses the normal FastAPI container pattern, and lets the Next.js app use a lean production image via `output: "standalone"`. The official Postgres image is a fine default for the DB layer. ([Docker Documentation][1])

Here’s the repo shape I’d start with.

## Repo structure

```text
codebase-agent-poc/
├─ compose.yml
├─ .env.example
├─ README.md
├─ apps/
│  ├─ frontend/
│  │  ├─ Dockerfile
│  │  ├─ .dockerignore
│  │  ├─ package.json
│  │  ├─ package-lock.json
│  │  ├─ next.config.mjs
│  │  ├─ public/
│  │  └─ src/
│  │     ├─ app/
│  │     │  ├─ layout.tsx
│  │     │  └─ page.tsx
│  │     ├─ components/
│  │     │  ├─ chat/
│  │     │  │  └─ AgentChat.tsx
│  │     │  ├─ artifacts/
│  │     │  │  └─ MermaidArtifact.tsx
│  │     │  └─ panels/
│  │     │     └─ EvidencePanel.tsx
│  │     └─ lib/
│  │        ├─ api.ts
│  │        ├─ ag-ui.ts
│  │        └─ artifact-types.ts
│  └─ backend/
│     ├─ Dockerfile
│     ├─ .dockerignore
│     ├─ requirements.txt
│     ├─ alembic.ini
│     ├─ migrations/
│     └─ app/
│        ├─ main.py
│        ├─ config.py
│        ├─ api/
│        │  └─ routes/
│        │     ├─ chat.py
│        │     ├─ threads.py
│        │     └─ health.py
│        ├─ agent/
│        │  ├─ graph.py
│        │  ├─ state.py
│        │  ├─ prompts.py
│        │  └─ nodes/
│        │     ├─ plan.py
│        │     ├─ investigate.py
│        │     ├─ decide.py
│        │     └─ answer.py
│        ├─ tools/
│        │  ├─ mcp_rag_client.py
│        │  ├─ diagrams.py
│        │  └─ citations.py
│        ├─ db/
│        │  ├─ session.py
│        │  ├─ models.py
│        │  └─ repositories/
│        │     ├─ threads.py
│        │     ├─ messages.py
│        │     └─ artifacts.py
│        └─ schemas/
│           ├─ chat.py
│           ├─ threads.py
│           └─ artifacts.py
```

## What lives where

* `frontend`: Next.js, CopilotKit, AG-UI client wiring, Mermaid rendering, polished chat/evidence/artifact UI.
* `backend`: FastAPI, LangGraph agent, MCP wrapper around your existing RAG API, persistence, SSE chat streaming.
* `postgres`: threads, messages, artifacts, citations, saved diagram source.

## Root `.env.example`

```bash
# ---------- Postgres ----------
POSTGRES_DB=codebase_agent
POSTGRES_USER=app
POSTGRES_PASSWORD=change-me

# ---------- Frontend ----------
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# ---------- Backend ----------
CORS_ALLOW_ORIGINS=http://localhost:3000
DATABASE_URL=postgresql+psycopg://app:change-me@postgres:5432/codebase_agent

# Your existing RAG service, running outside Compose for now
# Example if it runs on your host machine:
RAG_API_BASE_URL=http://host.docker.internal:9000

# ---------- LLM ----------
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1

# ---------- LangSmith ----------
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=codebase-agent-poc
```

## Root `compose.yml`

```yaml
name: codebase-agent-poc

services:
  frontend:
    build:
      context: ./apps/frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
    environment:
      NODE_ENV: production
      NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
    ports:
      - "3000:3000"
    depends_on:
      - backend
    restart: unless-stopped

  backend:
    build:
      context: ./apps/backend
      dockerfile: Dockerfile
    environment:
      APP_ENV: production
      HOST: 0.0.0.0
      PORT: 8000

      POSTGRES_DB: ${POSTGRES_DB:-codebase_agent}
      POSTGRES_USER: ${POSTGRES_USER:-app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-change-me}
      DATABASE_URL: ${DATABASE_URL:-postgresql+psycopg://app:change-me@postgres:5432/codebase_agent}

      CORS_ALLOW_ORIGINS: ${CORS_ALLOW_ORIGINS:-http://localhost:3000}
      RAG_API_BASE_URL: ${RAG_API_BASE_URL:-http://host.docker.internal:9000}

      OPENAI_API_KEY: ${OPENAI_API_KEY:-}
      OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4.1}

      LANGSMITH_TRACING: ${LANGSMITH_TRACING:-true}
      LANGSMITH_API_KEY: ${LANGSMITH_API_KEY:-}
      LANGSMITH_PROJECT: ${LANGSMITH_PROJECT:-codebase-agent-poc}
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      postgres:
        condition: service_healthy
    ports:
      - "8000:8000"
    restart: unless-stopped

  postgres:
    image: postgres:17
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-codebase_agent}
      POSTGRES_USER: ${POSTGRES_USER:-app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-change-me}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-app} -d ${POSTGRES_DB:-codebase_agent}"]
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped

volumes:
  postgres_data:
```

## `apps/frontend/Dockerfile`

This assumes a standard Next app with committed `package-lock.json`.

```dockerfile
# syntax=docker/dockerfile:1.7

FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:22-alpine AS builder
WORKDIR /app
ARG NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
ENV NEXT_PUBLIC_BACKEND_URL=${NEXT_PUBLIC_BACKEND_URL}
ENV NEXT_TELEMETRY_DISABLED=1

COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:22-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

RUN addgroup -S nodejs && adduser -S nextjs -G nodejs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000

CMD ["node", "server.js"]
```

## `apps/frontend/.dockerignore`

```dockerignore
node_modules
.next
npm-debug.log
Dockerfile
.dockerignore
.git
.gitignore
README.md
```

## `apps/frontend/next.config.mjs`

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
};

export default nextConfig;
```

## `apps/backend/Dockerfile`

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY app ./app
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## `apps/backend/.dockerignore`

```dockerignore
__pycache__
*.pyc
*.pyo
*.pyd
.venv
.env
.git
.gitignore
Dockerfile
.dockerignore
README.md
```

## `apps/backend/requirements.txt`

```txt
fastapi>=0.115
uvicorn[standard]>=0.34
sse-starlette>=2.2
httpx>=0.28

langgraph>=0.3
langsmith>=0.3
langchain-openai>=0.3

pydantic>=2.10
pydantic-settings>=2.7

sqlalchemy>=2.0
alembic>=1.14
psycopg[binary]>=3.2

orjson>=3.10
python-dotenv>=1.0
```

## Minimal backend entrypoint

This is just enough to make the container shape feel real.

### `apps/backend/app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.routes import chat, health, threads

app = FastAPI(
    title="Codebase Agent API",
    version="0.1.0",
)

origins = [origin.strip() for origin in settings.cors_allow_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(threads.router, prefix="/api/threads", tags=["threads"])
```

### `apps/backend/app/config.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "postgresql+psycopg://app:change-me@postgres:5432/codebase_agent"
    cors_allow_origins: str = "http://localhost:3000"

    rag_api_base_url: str = "http://host.docker.internal:9000"

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1"

    langsmith_tracing: str = "true"
    langsmith_api_key: str = ""
    langsmith_project: str = "codebase-agent-poc"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
```

### `apps/backend/app/api/routes/health.py`

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def healthcheck():
    return {"ok": True}
```

## How I’d structure the backend internals

This is the part I’d keep disciplined.

`agent/graph.py`

* compiles the LangGraph graph

`agent/state.py`

* message history
* current question
* investigation plan
* gathered evidence
* citations
* generated artifacts
* stop condition / confidence

`agent/nodes/plan.py`

* turns user question into an investigation plan

`agent/nodes/investigate.py`

* calls MCP tools repeatedly
* appends evidence
* follows symbol/service/dependency chains

`agent/nodes/decide.py`

* determines whether more exploration is needed

`agent/nodes/answer.py`

* produces final answer plus structured artifacts

`tools/mcp_rag_client.py`

* wraps your existing RAG API behind a small tool surface:

  * `semantic_search`
  * `get_file`
  * `get_symbol`
  * `get_symbol_references`
  * `get_callers`
  * `get_callees`
  * `get_dependency_chain`

`tools/diagrams.py`

* takes grounded evidence and emits Mermaid source
* stores diagram metadata + citations

`api/routes/chat.py`

* starts a run
* streams incremental events to the frontend via SSE
* persists thread/message/artifact state

## Frontend responsibilities

I’d keep the frontend opinionated and sales-friendly:

`components/chat/AgentChat.tsx`

* main CopilotKit chat surface
* streams assistant/tool events
* allows follow-up questions in same thread

`components/artifacts/MermaidArtifact.tsx`

* renders Mermaid source returned by the backend
* supports flowchart, sequence, graph, and class diagram views

`components/panels/EvidencePanel.tsx`

* shows files, symbols, and chains the agent used
* expandable citations and snippets

`lib/artifact-types.ts`

* typed artifact envelope from backend:

  * `answer`
  * `mermaid`
  * `evidence_card`
  * `file_reference`
  * `symbol_reference`

## The first routes I’d add

```text
GET  /health
POST /api/chat/stream
GET  /api/threads
GET  /api/threads/{thread_id}
POST /api/threads/{thread_id}/messages
GET  /api/threads/{thread_id}/artifacts
```

## How I’d run it

```bash
cp .env.example .env
docker compose up --build
```

Then:

* frontend: `http://localhost:3000`
* backend: `http://localhost:8000`
* FastAPI docs: `http://localhost:8000/docs` ([FastAPI][2])

## A couple of practical notes

This draft assumes:

* the **RAG service already exists**
* it stays **outside Compose** for now
* the backend wraps it as **embedded MCP tooling**

Later, if this gets approved, the easiest split is:

* keep `frontend` as-is
* keep `backend` as the agent API
* move `mcp_rag_client.py` into its own `apps/mcp/` service
* point the backend at `http://mcp:8100`

For the POC, though, I would **not** split it yet.

The one implementation detail I’d be careful about is the frontend backend URL. In this starter, `NEXT_PUBLIC_BACKEND_URL` is injected at build time, which is fine for a POC. If you later put both apps behind one domain, I’d switch the frontend to a relative `/api` path behind a reverse proxy instead. Next’s Docker docs explicitly support self-hosting and a minimal standalone runtime, which is why this starter leans on that shape. ([Next.js][3])

[1]: https://docs.docker.com/get-started/docker-concepts/running-containers/multi-container-applications/?utm_source=chatgpt.com "Multi-container applications"
[2]: https://fastapi.tiangolo.com/reference/openapi/docs/?utm_source=chatgpt.com "OpenAPI docs - FastAPI"
[3]: https://nextjs.org/docs/pages/api-reference/config/next-config-js/output?utm_source=chatgpt.com "next.config.js Options: output"
