# Phase 2: Persistence — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up dev tooling (ruff, pyright, pre-commit hooks), then add persistence layer with SQLAlchemy models (Thread, Message, Artifact, Citation), Alembic migration, Pydantic schemas, repository functions, and working CRUD routes.

**Architecture:** Standard layered approach — models define the DB schema, repositories encapsulate queries, schemas define API contracts, routes wire everything together. Tests use in-memory SQLite via FastAPI dependency override for fast, Docker-free testing. Pre-commit hooks enforce formatting and type checking on every commit.

**Tech Stack:** SQLAlchemy 2.0 (mapped_column), Alembic, Pydantic v2 (from_attributes), pytest, FastAPI TestClient, ruff, pyright, pre-commit, uv

---

## File Structure

### Create (Dev Tooling)
- `apps/backend/pyproject.toml` — ruff + pyright configuration
- `.pre-commit-config.yaml` — pre-commit hooks for ruff format, ruff check, pyright

### Create (Persistence)
- `apps/backend/app/db/models.py` — Thread, Message, Artifact, Citation ORM models
- `apps/backend/app/schemas/threads.py` — ThreadCreate, ThreadResponse
- `apps/backend/app/schemas/messages.py` — MessageCreate, MessageResponse
- `apps/backend/app/schemas/artifacts.py` — ArtifactResponse
- `apps/backend/app/db/repositories/__init__.py` (empty)
- `apps/backend/app/db/repositories/threads.py` — thread CRUD
- `apps/backend/app/db/repositories/messages.py` — message CRUD
- `apps/backend/app/db/repositories/artifacts.py` — artifact queries
- `apps/backend/tests/conftest.py` — test DB setup + fixtures
- `apps/backend/tests/test_threads.py` — route tests

### Modify
- `apps/backend/app/api/routes/threads.py` — replace stubs with real routes
- `apps/backend/migrations/env.py` — add model import for Alembic auto-detection
- Alembic migration (auto-generated)
- All existing Python files — ruff format pass

---

## Chunk 0: Dev Tooling

### Task 0: Ruff, Pyright, and Pre-commit Hooks

**Files:**
- Create: `apps/backend/pyproject.toml`
- Create: `apps/backend/requirements-dev.txt` (dev-only tools, NOT installed in Docker)
- Create: `.pre-commit-config.yaml`

- [ ] **Step 1: Create `apps/backend/requirements-dev.txt`**

```txt
-r requirements.txt
ruff~=0.11
pre-commit~=4.0
```

Note: `ruff` and `pre-commit` are dev-only tools. They must NOT be added to `requirements.txt` (which goes into the Docker image).

- [ ] **Step 2: Install dev dependencies**

```bash
cd apps/backend && source .venv/bin/activate && pip install -r requirements-dev.txt
```

- [ ] **Step 3: Create `apps/backend/pyproject.toml`**

```toml
[tool.ruff]
target-version = "py312"
line-length = 99

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]

[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "basic"
venvPath = "."
venv = ".venv"
```

- [ ] **Step 4: Create `.pre-commit-config.yaml` at repo root**

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.11.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: local
    hooks:
      - id: pyright
        name: pyright
        entry: bash -c 'cd apps/backend && uv run pyright'
        language: system
        types: [python]
        pass_filenames: false
```

- [ ] **Step 5: Install pre-commit hooks**

```bash
cd /path/to/repo && pre-commit install
```

- [ ] **Step 6: Run ruff format on existing code**

```bash
cd apps/backend && ruff format . && ruff check --fix .
```

- [ ] **Step 7: Run pyright on existing code**

```bash
cd apps/backend && uv run pyright
```

Fix any type errors that come up. Common issues:
- Missing type annotations on function parameters
- `None` checks needed for optional returns

- [ ] **Step 8: Commit**

```bash
git add apps/backend/pyproject.toml apps/backend/requirements-dev.txt .pre-commit-config.yaml
git add -u apps/backend/  # any formatting changes
git commit -m "chore: add ruff, pyright, and pre-commit hooks for code quality"
```

---

## Chunk 1: Models + Migration + Schemas

### Task 1: SQLAlchemy models

**Files:**
- Create: `apps/backend/app/db/models.py`

- [ ] **Step 1: Create `app/db/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Thread(Base):
    __tablename__ = "threads"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan", order_by="Message.created_at"
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("threads.id", ondelete="CASCADE")
    )
    role: Mapped[str] = mapped_column(String(50))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    thread: Mapped["Thread"] = relationship(back_populates="messages")
    artifacts: Mapped[list["Artifact"]] = relationship(
        back_populates="message", cascade="all, delete-orphan"
    )
    citations: Mapped[list["Citation"]] = relationship(
        back_populates="message", cascade="all, delete-orphan"
    )


class Artifact(Base):
    __tablename__ = "artifacts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("threads.id", ondelete="CASCADE")
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(50))
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    thread: Mapped["Thread"] = relationship(back_populates="artifacts")
    message: Mapped["Message | None"] = relationship(back_populates="artifacts")
    citations: Mapped[list["Citation"]] = relationship(
        back_populates="artifact", cascade="all, delete-orphan"
    )


class Citation(Base):
    __tablename__ = "citations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("artifacts.id", ondelete="CASCADE"), nullable=True
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), nullable=True
    )
    source_type: Mapped[str] = mapped_column(String(50))
    source_identifier: Mapped[str] = mapped_column(String(500))
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    artifact: Mapped["Artifact | None"] = relationship(back_populates="citations")
    message: Mapped["Message | None"] = relationship(back_populates="citations")
```

Design notes:
- Uses `sqlalchemy.Uuid` (not PostgreSQL-specific UUID) — works with both PostgreSQL and SQLite for testing
- Uses `sqlalchemy.JSON` (not JSONB) — portable across dialects, PostgreSQL still stores efficiently
- `onupdate=func.now()` on Thread.updated_at — Python-side trigger on row updates
- Cascade deletes: deleting a thread removes all its messages/artifacts/citations
- Messages ordered by created_at in the relationship

- [ ] **Step 2: Commit**

```bash
git add apps/backend/app/db/models.py
git commit -m "feat: add SQLAlchemy models for Thread, Message, Artifact, Citation"
```

---

### Task 2: Alembic migration

**Files:**
- Modify: `apps/backend/migrations/env.py` (add model import)
- Create: auto-generated migration file

- [ ] **Step 1: Update `migrations/env.py` to import models**

Add this import after the existing `from app.db.session import Base` line:

```python
import app.db.models  # noqa: F401 — register models with Base.metadata
```

- [ ] **Step 2: Generate Alembic migration**

Alembic needs a running PostgreSQL to introspect the current schema. Start Compose first, then generate:

```bash
# Ensure services are up (need Postgres)
docker compose up -d postgres backend

# Generate migration inside the backend container
docker compose exec backend alembic revision --autogenerate -m "create threads messages artifacts citations tables"

# Copy the generated migration file to your local tree
docker compose cp backend:/app/migrations/versions/ apps/backend/migrations/versions/

# Stop services
docker compose down
```

Alternatively, if you have Postgres running locally on port 5432 with the right credentials, run locally:

```bash
cd apps/backend && DATABASE_URL=postgresql+psycopg://app:change-me@localhost:5432/codebase_agent alembic revision --autogenerate -m "create threads messages artifacts citations tables"
```

Expected: Creates a migration file in `migrations/versions/` with `create_table` operations for all 4 tables.

- [ ] **Step 3: Verify migration file looks correct**

Inspect the generated migration — it should have:
- `op.create_table("threads", ...)` with id (uuid), title, created_at, updated_at
- `op.create_table("messages", ...)` with id, thread_id (FK), role, content, created_at
- `op.create_table("artifacts", ...)` with id, thread_id (FK), message_id (FK nullable), type, title, payload_json, created_at
- `op.create_table("citations", ...)` with id, artifact_id (FK nullable), message_id (FK nullable), source_type, source_identifier, label, metadata_json

- [ ] **Step 4: Commit**

```bash
git add apps/backend/migrations/
git commit -m "feat: add initial database migration for persistence models"
```

---

### Task 3: Pydantic schemas

**Files:**
- Create: `apps/backend/app/schemas/threads.py`
- Create: `apps/backend/app/schemas/messages.py`
- Create: `apps/backend/app/schemas/artifacts.py`

- [ ] **Step 1: Create `app/schemas/threads.py`**

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ThreadCreate(BaseModel):
    title: str | None = None


class ThreadResponse(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **Step 2: Create `app/schemas/messages.py`**

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class MessageCreate(BaseModel):
    role: str
    content: str


class MessageResponse(BaseModel):
    id: UUID
    thread_id: UUID
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **Step 3: Create `app/schemas/artifacts.py`**

```python
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ArtifactResponse(BaseModel):
    id: UUID
    thread_id: UUID
    message_id: UUID | None
    type: str
    title: str | None
    payload_json: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **Step 4: Commit**

```bash
git add apps/backend/app/schemas/
git commit -m "feat: add Pydantic schemas for threads, messages, and artifacts"
```

---

## Chunk 2: Repositories + Routes + Tests

### Task 4: Repository functions

**Files:**
- Create: `apps/backend/app/db/repositories/__init__.py` (empty)
- Create: `apps/backend/app/db/repositories/threads.py`
- Create: `apps/backend/app/db/repositories/messages.py`
- Create: `apps/backend/app/db/repositories/artifacts.py`

- [ ] **Step 1: Create `app/db/repositories/__init__.py`** (empty)

- [ ] **Step 2: Create `app/db/repositories/threads.py`**

```python
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Thread


def create_thread(db: Session, *, title: str | None = None) -> Thread:
    thread = Thread(title=title)
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return thread


def get_thread(db: Session, thread_id: UUID) -> Thread | None:
    return db.get(Thread, thread_id)


def list_threads(db: Session, *, limit: int = 50, offset: int = 0) -> list[Thread]:
    stmt = select(Thread).order_by(Thread.updated_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())
```

- [ ] **Step 3: Create `app/db/repositories/messages.py`**

```python
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Message, Thread


def create_message(
    db: Session, *, thread_id: UUID, role: str, content: str
) -> Message:
    message = Message(thread_id=thread_id, role=role, content=content)
    db.add(message)

    # Touch the thread's updated_at (use func.now() since message.created_at
    # is a server_default and is None until the INSERT is flushed)
    thread = db.get(Thread, thread_id)
    if thread is not None:
        thread.updated_at = func.now()

    db.commit()
    db.refresh(message)
    return message


def list_messages(db: Session, *, thread_id: UUID) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.thread_id == thread_id)
        .order_by(Message.created_at)
    )
    return list(db.scalars(stmt).all())
```

- [ ] **Step 4: Create `app/db/repositories/artifacts.py`**

```python
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Artifact


def list_artifacts(db: Session, *, thread_id: UUID) -> list[Artifact]:
    stmt = (
        select(Artifact)
        .where(Artifact.thread_id == thread_id)
        .order_by(Artifact.created_at)
    )
    return list(db.scalars(stmt).all())
```

- [ ] **Step 5: Commit**

```bash
git add apps/backend/app/db/repositories/
git commit -m "feat: add repository functions for threads, messages, and artifacts"
```

---

### Task 5: Implement thread routes

**Files:**
- Modify: `apps/backend/app/api/routes/threads.py` — replace stubs with real implementations

- [ ] **Step 1: Replace `app/api/routes/threads.py`**

```python
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.repositories import artifacts as artifact_repo
from app.db.repositories import messages as message_repo
from app.db.repositories import threads as thread_repo
from app.db.session import get_db
from app.schemas.artifacts import ArtifactResponse
from app.schemas.messages import MessageCreate, MessageResponse
from app.schemas.threads import ThreadCreate, ThreadResponse

router = APIRouter()


@router.post("/", response_model=ThreadResponse, status_code=201)
def create_thread(body: ThreadCreate, db: Session = Depends(get_db)):
    return thread_repo.create_thread(db, title=body.title)


@router.get("/", response_model=list[ThreadResponse])
def list_threads(db: Session = Depends(get_db)):
    return thread_repo.list_threads(db)


@router.get("/{thread_id}", response_model=ThreadResponse)
def get_thread(thread_id: UUID, db: Session = Depends(get_db)):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return thread


@router.post("/{thread_id}/messages", response_model=MessageResponse, status_code=201)
def create_message(
    thread_id: UUID, body: MessageCreate, db: Session = Depends(get_db)
):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return message_repo.create_message(
        db, thread_id=thread_id, role=body.role, content=body.content
    )


@router.get("/{thread_id}/artifacts", response_model=list[ArtifactResponse])
def list_artifacts(thread_id: UUID, db: Session = Depends(get_db)):
    thread = thread_repo.get_thread(db, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    return artifact_repo.list_artifacts(db, thread_id=thread_id)
```

Note: Added `POST /` for creating threads (needed for testing and API completeness). All routes use `Depends(get_db)` for DB session injection.

- [ ] **Step 2: Commit**

```bash
git add apps/backend/app/api/routes/threads.py
git commit -m "feat: implement thread, message, and artifact CRUD routes"
```

---

### Task 6: Tests

**Files:**
- Create: `apps/backend/tests/conftest.py`
- Create: `apps/backend/tests/test_threads.py`

- [ ] **Step 1: Create `tests/conftest.py`**

```python
import pytest
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from app.main import app

# In-memory SQLite for fast, Docker-free testing
TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Enable foreign key enforcement in SQLite (off by default)
from sqlalchemy import event

@event.listens_for(TEST_ENGINE, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
TestSession = sessionmaker(bind=TEST_ENGINE)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    import app.db.models  # noqa: F401 — register models with Base

    Base.metadata.create_all(TEST_ENGINE)
    yield
    Base.metadata.drop_all(TEST_ENGINE)


@pytest.fixture()
def db():
    connection = TEST_ENGINE.connect()
    transaction = connection.begin()
    session = TestSession(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    def _override():
        yield db

    app.dependency_overrides[get_db] = _override
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

Design notes:
- Uses in-memory SQLite with `StaticPool` (same connection shared across threads) — no Docker needed for tests
- PRAGMA foreign_keys=ON ensures FK constraints are enforced in SQLite (off by default)
- Each test gets a fresh transaction that rolls back — complete isolation
- `client` fixture overrides `get_db` so route tests use the test DB
- Existing health tests continue to work (they don't use `db` or `client` fixtures)

- [ ] **Step 2: Create `tests/test_threads.py`**

```python
import uuid


def test_create_thread(client):
    resp = client.post("/api/threads/", json={"title": "Test Thread"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Test Thread"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_thread_no_title(client):
    resp = client.post("/api/threads/", json={})
    assert resp.status_code == 201
    assert resp.json()["title"] is None


def test_list_threads_empty(client):
    resp = client.get("/api/threads/")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_threads(client):
    client.post("/api/threads/", json={"title": "Thread 1"})
    client.post("/api/threads/", json={"title": "Thread 2"})
    resp = client.get("/api/threads/")
    assert resp.status_code == 200
    threads = resp.json()
    assert len(threads) == 2


def test_get_thread(client):
    create_resp = client.post("/api/threads/", json={"title": "My Thread"})
    thread_id = create_resp.json()["id"]

    resp = client.get(f"/api/threads/{thread_id}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "My Thread"


def test_get_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/threads/{fake_id}")
    assert resp.status_code == 404


def test_create_message(client):
    create_resp = client.post("/api/threads/", json={"title": "Chat"})
    thread_id = create_resp.json()["id"]

    resp = client.post(
        f"/api/threads/{thread_id}/messages",
        json={"role": "user", "content": "Hello"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["role"] == "user"
    assert data["content"] == "Hello"
    assert data["thread_id"] == thread_id


def test_create_message_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.post(
        f"/api/threads/{fake_id}/messages",
        json={"role": "user", "content": "Hello"},
    )
    assert resp.status_code == 404


def test_list_artifacts_empty(client):
    create_resp = client.post("/api/threads/", json={"title": "Art"})
    thread_id = create_resp.json()["id"]

    resp = client.get(f"/api/threads/{thread_id}/artifacts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_artifacts_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/threads/{fake_id}/artifacts")
    assert resp.status_code == 404
```

- [ ] **Step 3: Run all tests**

```bash
cd apps/backend && source .venv/bin/activate && python -m pytest tests/ -v
```

Expected: All tests pass (2 health + 10 thread/message/artifact tests = 12 total).

- [ ] **Step 4: Commit**

```bash
git add apps/backend/tests/
git commit -m "test: add persistence layer tests for threads, messages, and artifacts"
```

---

### Task 7: E2E verification with Docker Compose

- [ ] **Step 1: Start services**

```bash
cp .env.example .env
docker compose up --build -d
```

- [ ] **Step 2: Wait for services**

```bash
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 2; done
```

- [ ] **Step 3: Run Alembic migration inside the backend container**

```bash
docker compose exec backend alembic upgrade head
```

Expected: Migration runs successfully, creates all 4 tables.

- [ ] **Step 4: Test thread creation**

```bash
curl -X POST http://localhost:8000/api/threads/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Test Thread"}'
```

Expected: 201 with `{"id": "...", "title": "Test Thread", "created_at": "...", "updated_at": "..."}`

- [ ] **Step 5: Test message creation**

```bash
# Use the thread_id from Step 4
curl -X POST http://localhost:8000/api/threads/<THREAD_ID>/messages \
  -H "Content-Type: application/json" \
  -d '{"role": "user", "content": "Where is auth handled?"}'
```

Expected: 201 with message response.

- [ ] **Step 6: Test list threads**

```bash
curl http://localhost:8000/api/threads/
```

Expected: 200 with array containing the created thread.

- [ ] **Step 7: Verify FastAPI docs show new routes**

```bash
curl -s http://localhost:8000/openapi.json | python3 -m json.tool | head -50
```

Expected: Shows all CRUD routes with typed schemas.

- [ ] **Step 8: Tear down**

```bash
docker compose down
```

- [ ] **Step 9: Fix any issues and commit**

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Unit tests | `cd apps/backend && python -m pytest tests/ -v` | 12 PASSED |
| Health endpoint | `curl http://localhost:8000/health` | `{"ok":true}` |
| DB readiness | `curl http://localhost:8000/health/ready` | `{"ok":true,"db":"connected"}` |
| Migration | `docker compose exec backend alembic upgrade head` | 4 tables created |
| Create thread | `POST /api/threads/` | 201 + thread JSON |
| Create message | `POST /api/threads/{id}/messages` | 201 + message JSON |
| List threads | `GET /api/threads/` | 200 + array |
| Get thread | `GET /api/threads/{id}` | 200 + thread JSON |
| List artifacts | `GET /api/threads/{id}/artifacts` | 200 + empty array |

---

## Pitfalls

1. **SQLite vs PostgreSQL differences in tests**: Using `sqlalchemy.Uuid` and `sqlalchemy.JSON` (not PostgreSQL-specific types) ensures test compatibility. The types automatically map to native types on each dialect.
2. **Alembic needs models imported**: `migrations/env.py` must import `app.db.models` so Alembic can detect the tables for auto-generation.
3. **`onupdate=func.now()` is Python-side**: It triggers on SQLAlchemy `.commit()`, not a DB trigger. The repository uses `thread.updated_at = func.now()` (a SQL expression, not `message.created_at` which is None before flush).
4. **Transaction rollback in tests**: Each test runs in a transaction that rolls back, ensuring complete isolation without table recreation.
5. **`StaticPool` for SQLite**: Required for in-memory SQLite with FastAPI's dependency injection (same connection across threads).
6. **Trailing slashes**: FastAPI routes defined as `/` with the threads router at `/api/threads` means the full path is `/api/threads/`. Both with and without trailing slash should work due to FastAPI's redirect behavior, but tests should use the canonical form.
