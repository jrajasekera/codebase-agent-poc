# Phase 1: Skeleton — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Scaffold the monorepo with working frontend, backend, and database containers connected via Docker Compose, with a passing health endpoint test.

**Architecture:** Three-service Docker Compose app (frontend Next.js, backend FastAPI, Postgres 17). Backend exposes a health endpoint and stub routes. Frontend renders a dark-themed shell page. DB connection is verified via Docker Compose.

**Tech Stack:** Next.js 15, Tailwind CSS, FastAPI, SQLAlchemy 2.0, Alembic, Postgres 17, Docker Compose, pytest

---

## File Structure

### Root
- Create: `compose.yml`
- Create: `.env.example`
- Create: `.gitignore`

### Backend (`apps/backend/`)
- Create: `Dockerfile`
- Create: `.dockerignore`
- Create: `requirements.txt`
- Create: `alembic.ini`
- Create: `migrations/env.py`
- Create: `migrations/script.py.mako`
- Create: `migrations/versions/.gitkeep`
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `app/config.py`
- Create: `app/api/__init__.py`
- Create: `app/api/routes/__init__.py`
- Create: `app/api/routes/health.py`
- Create: `app/api/routes/chat.py` (stub — 501)
- Create: `app/api/routes/threads.py` (stub — 501)
- Create: `app/db/__init__.py`
- Create: `app/db/session.py`
- Create: `tests/__init__.py`
- Create: `tests/test_health.py`

### Frontend (`apps/frontend/`)
- Generated via `create-next-app`, then customized:
- Modify: `next.config` → add `output: "standalone"`
- Modify: `src/app/layout.tsx` → dark theme, Inter font, app metadata
- Modify: `src/app/page.tsx` → shell page with title + disabled input
- Modify: `src/app/globals.css` → strip to Tailwind import only
- Create: `Dockerfile`
- Create: `.dockerignore`

---

## Chunk 1: Backend + Root Scaffolding

### Task 1: Root files

**Files:**
- Create: `.gitignore`
- Create: `.env.example`

- [ ] **Step 1: Create `.gitignore`**

```gitignore
# Environment
.env
.env.local
.env.*.local

# Python
__pycache__/
*.pyc
*.pyo
*.pyd
.venv/
*.egg-info/
dist/
build/

# Node
node_modules/
.next/
npm-debug.log

# Docker
postgres_data/

# IDE
.vscode/
.idea/
*.swp
*.swo
.DS_Store
```

- [ ] **Step 2: Create `.env.example`**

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
RAG_API_BASE_URL=http://host.docker.internal:9000

# ---------- LLM ----------
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1

# ---------- LangSmith ----------
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=codebase-agent-poc
```

- [ ] **Step 3: Commit**

```bash
git add .gitignore .env.example
git commit -m "chore: add root .gitignore and .env.example"
```

> **Note:** A symlink `apps/backend/.env -> ../../.env` will be created in Task 2 so that running pytest/alembic from the backend directory picks up the root `.env` file.

---

### Task 2: Backend core — config, routes, and entrypoint

**Files:**
- Create: `apps/backend/requirements.txt`
- Create: `apps/backend/app/__init__.py` (empty)
- Create: `apps/backend/app/api/__init__.py` (empty)
- Create: `apps/backend/app/api/routes/__init__.py` (empty)
- Create: `apps/backend/app/db/__init__.py` (empty)
- Create: `apps/backend/app/agent/__init__.py` (empty)
- Create: `apps/backend/app/tools/__init__.py` (empty)
- Create: `apps/backend/app/schemas/__init__.py` (empty)
- Create: `apps/backend/.env` (symlink → `../../.env`)
- Create: `apps/backend/app/config.py`
- Create: `apps/backend/app/api/routes/health.py`
- Create: `apps/backend/app/api/routes/chat.py`
- Create: `apps/backend/app/api/routes/threads.py`
- Create: `apps/backend/app/main.py`

- [ ] **Step 1: Create directory structure and empty `__init__.py` files**

```bash
mkdir -p apps/backend/{app/api/routes,app/db,app/agent,app/tools,app/schemas,migrations/versions,tests}
touch apps/backend/app/__init__.py
touch apps/backend/app/api/__init__.py
touch apps/backend/app/api/routes/__init__.py
touch apps/backend/app/db/__init__.py
touch apps/backend/app/agent/__init__.py
touch apps/backend/app/tools/__init__.py
touch apps/backend/app/schemas/__init__.py
ln -s ../../.env apps/backend/.env
```

- [ ] **Step 2: Create `requirements.txt`**

```txt
fastapi~=0.115
uvicorn[standard]~=0.34
sse-starlette~=2.2
httpx~=0.28

langgraph~=0.3
langsmith~=0.3
langchain-openai~=0.3

pydantic~=2.10
pydantic-settings~=2.7

sqlalchemy~=2.0
alembic~=1.14
psycopg[binary]~=3.2

orjson~=3.10
python-dotenv~=1.0

pytest~=8.0
```

- [ ] **Step 3: Create `app/config.py`**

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

    langsmith_tracing: bool = True
    langsmith_api_key: str = ""
    langsmith_project: str = "codebase-agent-poc"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
```

- [ ] **Step 4: Create `app/api/routes/health.py`**

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def healthcheck():
    return {"ok": True}
```

> **Note:** A `/health/ready` endpoint that verifies DB connectivity will be added in Task 4 after `db/session.py` exists.

- [ ] **Step 5: Create `app/api/routes/chat.py` (stub)**

```python
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.post("/stream")
async def chat_stream():
    raise HTTPException(status_code=501, detail="Not implemented")
```

- [ ] **Step 6: Create `app/api/routes/threads.py` (stub)**

```python
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/")
async def list_threads():
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/{thread_id}")
async def get_thread(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")


@router.post("/{thread_id}/messages")
async def create_message(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/{thread_id}/artifacts")
async def list_artifacts(thread_id: str):
    raise HTTPException(status_code=501, detail="Not implemented")
```

- [ ] **Step 7: Create `app/main.py`**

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

- [ ] **Step 8: Commit**

```bash
git add apps/backend/
git commit -m "feat: add backend core — FastAPI app with config and route stubs"
```

---

### Task 3: Backend health endpoint test (TDD verification)

**Files:**
- Create: `apps/backend/tests/__init__.py` (empty)
- Create: `apps/backend/tests/test_health.py`

- [ ] **Step 1: Create test file**

```python
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_health_method_not_allowed():
    response = client.post("/health")
    assert response.status_code == 405
```

- [ ] **Step 2: Run tests**

```bash
cd apps/backend && python -m pytest tests/ -v
```

Expected: Both tests PASS.

- [ ] **Step 3: Commit**

```bash
git add apps/backend/tests/
git commit -m "test: add health endpoint tests"
```

---

### Task 4: Backend DB session and Alembic

**Files:**
- Create: `apps/backend/app/db/session.py`
- Create: `apps/backend/alembic.ini`
- Create: `apps/backend/migrations/env.py`
- Create: `apps/backend/migrations/script.py.mako`
- Create: `apps/backend/migrations/versions/.gitkeep`

- [ ] **Step 1: Create `app/db/session.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, echo=(settings.app_env == "development"))

SessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency that yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: Create `alembic.ini`**

```ini
[alembic]
script_location = migrations
sqlalchemy.url = postgresql+psycopg://app:change-me@postgres:5432/codebase_agent

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 3: Create `migrations/env.py`**

```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import settings
from app.db.session import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", settings.database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 4: Create `migrations/script.py.mako`**

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 5: Create `migrations/versions/.gitkeep`** (empty file)

- [ ] **Step 6: Add `/health/ready` endpoint to `app/api/routes/health.py`**

Update health.py to add a readiness check that verifies DB connectivity:

```python
from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import engine

router = APIRouter()


@router.get("/health")
def healthcheck():
    return {"ok": True}


@router.get("/health/ready")
def readiness():
    """Readiness check — verifies the app can reach the database."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"ok": True, "db": "connected"}
```

- [ ] **Step 7: Commit**

```bash
git add apps/backend/app/db/ apps/backend/alembic.ini apps/backend/migrations/ apps/backend/app/api/routes/health.py
git commit -m "feat: add SQLAlchemy DB session, Alembic setup, and DB readiness endpoint"
```

---

### Task 5: Backend Dockerfile

**Files:**
- Create: `apps/backend/Dockerfile`
- Create: `apps/backend/.dockerignore`

- [ ] **Step 1: Create `Dockerfile`**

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

- [ ] **Step 2: Create `.dockerignore`**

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
tests
```

- [ ] **Step 3: Commit**

```bash
git add apps/backend/Dockerfile apps/backend/.dockerignore
git commit -m "chore: add backend Dockerfile and .dockerignore"
```

---

## Chunk 2: Frontend + Docker Compose + Verification

### Task 6: Frontend scaffold

- [ ] **Step 1: Generate Next.js app**

```bash
cd apps
npx create-next-app@15 frontend \
  --typescript \
  --tailwind \
  --eslint \
  --app \
  --src-dir \
  --use-npm \
  --turbopack
```

Handle any interactive prompts (import alias, etc.) with defaults.

- [ ] **Step 2: Update `next.config` for standalone output**

The generated file may be `next.config.ts` or `next.config.mjs`. Either way, ensure it contains `output: "standalone"`.

If `next.config.ts`:
```typescript
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
};

export default nextConfig;
```

If `next.config.mjs`:
```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
};

export default nextConfig;
```

- [ ] **Step 3: Replace `src/app/layout.tsx`**

```tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Codebase Agent",
  description: "AI-powered codebase investigation assistant",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-gray-950 text-gray-100 antialiased`}>
        {children}
      </body>
    </html>
  );
}
```

- [ ] **Step 4: Replace `src/app/page.tsx`**

```tsx
export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl text-center">
        <h1 className="mb-2 text-4xl font-bold tracking-tight text-white">
          Codebase Agent
        </h1>
        <p className="mb-8 text-lg text-gray-400">
          Ask questions about your codebase and get grounded, evidence-backed answers.
        </p>
        <div className="relative">
          <input
            type="text"
            placeholder="Ask a question about the codebase..."
            disabled
            className="w-full rounded-xl border border-gray-700 bg-gray-900 px-5 py-4 text-gray-300 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
          />
          <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs text-gray-600">
            Coming soon
          </span>
        </div>
      </div>
    </main>
  );
}
```

- [ ] **Step 5: Simplify `src/app/globals.css`**

Strip the generated CSS down to just the Tailwind import. For Tailwind v4 (default with latest create-next-app):

```css
@import "tailwindcss";
```

If Tailwind v3 was generated instead, use:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

- [ ] **Step 6: Create stub directories for components and lib**

```bash
mkdir -p apps/frontend/src/components/chat
mkdir -p apps/frontend/src/components/artifacts
mkdir -p apps/frontend/src/components/panels
mkdir -p apps/frontend/src/lib
touch apps/frontend/src/components/.gitkeep
touch apps/frontend/src/lib/.gitkeep
```

- [ ] **Step 7: Verify frontend builds locally**

```bash
cd apps/frontend && npm run build
```

Expected: Build succeeds with standalone output.

- [ ] **Step 8: Commit**

```bash
git add apps/frontend/
git commit -m "feat: scaffold frontend with Next.js shell page"
```

---

### Task 7: Frontend Dockerfile and Docker Compose

**Files:**
- Create: `apps/frontend/Dockerfile`
- Create: `apps/frontend/.dockerignore`
- Create: `compose.yml`

- [ ] **Step 1: Create `apps/frontend/Dockerfile`**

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

- [ ] **Step 2: Create `apps/frontend/.dockerignore`**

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

- [ ] **Step 3: Create `compose.yml`**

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
      backend:
        condition: service_healthy
    restart: unless-stopped

  backend:
    build:
      context: ./apps/backend
      dockerfile: Dockerfile
    environment:
      APP_ENV: production
      HOST: 0.0.0.0
      PORT: 8000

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
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 10s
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

- [ ] **Step 4: Commit**

```bash
git add apps/frontend/Dockerfile apps/frontend/.dockerignore compose.yml
git commit -m "feat: add frontend Dockerfile and Docker Compose config"
```

---

### Task 8: End-to-end verification

- [ ] **Step 1: Copy env file**

```bash
cp .env.example .env
```

- [ ] **Step 2: Build and start all services**

```bash
docker compose up --build -d
```

- [ ] **Step 3: Wait for services to be healthy**

```bash
# Wait up to 60s for backend to be healthy (compose healthcheck handles this,
# but we also verify from the host)
for i in $(seq 1 30); do
  curl -sf http://localhost:8000/health && break
  sleep 2
done
```

- [ ] **Step 4: Verify health endpoint**

```bash
curl http://localhost:8000/health
```

Expected: `{"ok":true}`

- [ ] **Step 5: Verify DB connectivity via readiness endpoint**

```bash
curl http://localhost:8000/health/ready
```

Expected: `{"ok":true,"db":"connected"}`

- [ ] **Step 6: Verify frontend loads**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000
```

Expected: `200`

- [ ] **Step 7: Verify all services healthy**

```bash
docker compose ps
```

Expected: postgres and backend show `healthy`

- [ ] **Step 8: Verify FastAPI docs accessible**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs
```

Expected: `200`

- [ ] **Step 9: Tear down**

```bash
docker compose down
```

- [ ] **Step 10: Fix any issues found and commit**

If any verification step fails, fix the issue and commit the fix.

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Backend tests | `cd apps/backend && python -m pytest tests/ -v` | 2 PASSED |
| Health endpoint | `curl http://localhost:8000/health` | `{"ok":true}` |
| DB connectivity | `curl http://localhost:8000/health/ready` | `{"ok":true,"db":"connected"}` |
| Frontend loads | `curl -s -o /dev/null -w "%{http_code}" http://localhost:3000` | `200` |
| Services healthy | `docker compose ps` | postgres + backend: `healthy` |
| API docs | `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs` | `200` |

---

## Pitfalls

1. **Tailwind v3 vs v4**: `create-next-app` may generate either version. The globals.css and config files differ. Adapt the CSS import accordingly (`@import "tailwindcss"` for v4, `@tailwind` directives for v3).
2. **`next.config.ts` vs `.mjs`**: Both work. Just ensure `output: "standalone"` is set.
3. **`package-lock.json` required**: The frontend Dockerfile uses `npm ci` which requires it. `create-next-app --use-npm` generates it.
4. **Alembic commands must run from `apps/backend/`**: Because `app/config` and `app/db/session` are relative imports.
5. **`psycopg[binary]`**: Pre-built wheels work in Docker (Linux) and most macOS. If local install fails on Apple Silicon, this doesn't block Docker builds.
