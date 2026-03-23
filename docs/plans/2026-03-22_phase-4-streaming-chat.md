# Phase 4: Streaming Chat — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wire the LangGraph agent to a streaming endpoint via CopilotKit SDK and build a polished frontend chat UI with visible agent activity.

**Architecture:** Backend exposes the LangGraph agent via `ag-ui-langgraph` FastAPI endpoint. Frontend uses CopilotKit React components (`<CopilotChat />`) connected through a Next.js API route that proxies to the backend via `LangGraphHttpAgent`. This gives us streaming chat with built-in agent activity visibility.

**Tech Stack:** copilotkit + ag-ui-langgraph (backend), @copilotkit/react-core + @copilotkit/react-ui + @copilotkit/runtime (frontend)

---

## File Structure

### Create
- `apps/frontend/src/app/api/copilotkit/route.ts` — Next.js API route proxying to backend
- `apps/frontend/src/app/chat/page.tsx` — Chat page with CopilotChat component

### Modify
- `apps/backend/requirements.txt` — add copilotkit, ag-ui-langgraph
- `apps/backend/app/main.py` — add CopilotKit AG-UI endpoint
- `apps/frontend/package.json` — add CopilotKit packages
- `apps/frontend/src/app/layout.tsx` — wrap with CopilotKit provider
- `apps/frontend/src/app/page.tsx` — update to link to chat
- `compose.yml` — add BACKEND_INTERNAL_URL env var for frontend

---

## Chunk 1: Backend AG-UI Endpoint

### Task 1: Backend CopilotKit endpoint

**Files:**
- Modify: `apps/backend/requirements.txt`
- Modify: `apps/backend/app/main.py`

- [ ] **Step 1: Add CopilotKit dependencies to `requirements.txt`**

Append to `apps/backend/requirements.txt`:

```txt
copilotkit>=0.1
ag-ui-langgraph>=0.1
```

Note: These packages are new and versioning may differ. Use the latest available versions. Install with `pip install copilotkit ag-ui-langgraph` to discover exact versions, then pin accordingly.

- [ ] **Step 2: Install the new dependencies**

```bash
cd apps/backend && source .venv/bin/activate && pip install copilotkit ag-ui-langgraph
```

- [ ] **Step 3: Modify `app/main.py` to add the CopilotKit endpoint**

Add the following after the existing router includes:

```python
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from copilotkit import LangGraphAGUIAgent
from app.agent.graph import build_graph

# Build the agent graph once at startup
agent_graph = build_graph()

# Expose the agent via the AG-UI protocol for CopilotKit
add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="codebase_agent",
        description="An AI agent that investigates codebases to answer questions with grounded evidence.",
        graph=agent_graph,
    ),
    path="/api/copilotkit",
)
```

Also update `app/api/routes/chat.py` to document the deprecation:

```python
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.post("/stream")
async def chat_stream():
    """Deprecated: Use /api/copilotkit endpoint instead (CopilotKit AG-UI protocol)."""
    return JSONResponse(
        status_code=410,
        content={"detail": "Use /api/copilotkit endpoint instead"},
    )
```

The full `main.py` should look like:

```python
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from copilotkit import LangGraphAGUIAgent
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.graph import build_graph
from app.api.routes import chat, health, threads
from app.config import settings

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

# CopilotKit AG-UI endpoint for the codebase investigation agent
agent_graph = build_graph()
add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="codebase_agent",
        description="An AI agent that investigates codebases to answer questions with grounded evidence.",
        graph=agent_graph,
    ),
    path="/api/copilotkit",
)
```

**Note:** `build_graph()` constructs a `ChatOpenAI` instance but does NOT validate the API key at construction time. The app will start fine without a key — actual calls will fail at runtime when a user sends a message. This is acceptable for development.

- [ ] **Step 4: Verify the backend still starts**

```bash
cd apps/backend && source .venv/bin/activate && OPENAI_API_KEY=test-key uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Verify: `curl http://localhost:8000/health` returns `{"ok":true}`.
Then stop the server.

- [ ] **Step 5: Run existing tests**

```bash
cd apps/backend && python -m pytest tests/ -v
```

Expected: All 14 tests pass (existing health + thread + agent tests).

- [ ] **Step 6: Run ruff and pyright**

```bash
cd apps/backend && ruff format . && ruff check --fix . && uv run pyright
```

- [ ] **Step 7: Commit**

```bash
git add apps/backend/requirements.txt apps/backend/app/main.py apps/backend/app/api/routes/chat.py
git commit -m "feat: add CopilotKit AG-UI endpoint for agent streaming"
```

---

## Chunk 2: Frontend CopilotKit Integration

### Task 2: Install CopilotKit packages

**Files:**
- Modify: `apps/frontend/package.json`

- [ ] **Step 1: Install CopilotKit packages**

```bash
cd apps/frontend && npm install @copilotkit/react-core @copilotkit/react-ui @copilotkit/runtime
```

- [ ] **Step 2: Commit**

```bash
git add apps/frontend/package.json apps/frontend/package-lock.json
git commit -m "chore: install CopilotKit frontend packages"
```

---

### Task 3: Create CopilotKit API route and update layout

**Files:**
- Create: `apps/frontend/src/app/api/copilotkit/route.ts`
- Modify: `apps/frontend/src/app/layout.tsx`

- [ ] **Step 1: Create `src/app/api/copilotkit/route.ts`**

This Next.js API route acts as a proxy — the CopilotKit frontend calls this route, which forwards to the Python backend.

```typescript
import {
  CopilotRuntime,
  copilotRuntimeNextJSAppRouterEndpoint,
  LangGraphHttpAgent,
} from "@copilotkit/runtime";
import { NextRequest } from "next/server";

const backendUrl =
  process.env.BACKEND_INTERNAL_URL ||
  process.env.NEXT_PUBLIC_BACKEND_URL ||
  "http://localhost:8000";

const runtime = new CopilotRuntime({
  agents: {
    codebase_agent: new LangGraphHttpAgent({
      url: `${backendUrl}/api/copilotkit`,
    }),
  },
});

export const POST = async (req: NextRequest) => {
  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    runtime,
    endpoint: "/api/copilotkit",
  });
  return handleRequest(req);
};
```

Note: `BACKEND_INTERNAL_URL` is used for Docker (where the frontend container reaches the backend via `http://backend:8000`). Falls back to `NEXT_PUBLIC_BACKEND_URL` for local dev.

- [ ] **Step 2: Update `src/app/layout.tsx`**

Wrap the app with the CopilotKit provider:

```tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { CopilotKit } from "@copilotkit/react-core";
import "@copilotkit/react-ui/styles.css";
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
        <CopilotKit runtimeUrl="/api/copilotkit" agent="codebase_agent">
          {children}
        </CopilotKit>
      </body>
    </html>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add apps/frontend/src/app/api/copilotkit/route.ts apps/frontend/src/app/layout.tsx
git commit -m "feat: add CopilotKit runtime API route and provider"
```

---

### Task 4: Create chat page

**Files:**
- Create: `apps/frontend/src/app/chat/page.tsx`
- Modify: `apps/frontend/src/app/page.tsx`

- [ ] **Step 1: Create `src/app/chat/page.tsx`**

```tsx
"use client";

import { CopilotChat } from "@copilotkit/react-ui";

export default function ChatPage() {
  return (
    <div className="flex h-screen flex-col">
      {/* Header */}
      <header className="flex items-center border-b border-gray-800 px-6 py-4">
        <h1 className="text-lg font-semibold text-white">Codebase Agent</h1>
      </header>

      {/* Chat area */}
      <div className="flex-1 overflow-hidden">
        <CopilotChat
          className="h-full"
          labels={{
            title: "Codebase Investigation",
            initial: "Ask me anything about the codebase. I'll investigate using search and file retrieval tools to find evidence-backed answers.",
            placeholder: "Ask a question about the codebase...",
          }}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Update `src/app/page.tsx` — redirect or link to chat**

Replace the shell page with a redirect to the chat page:

```tsx
import { redirect } from "next/navigation";

export default function Home() {
  redirect("/chat");
}
```

- [ ] **Step 3: Add dark theme overrides for CopilotKit**

Create `apps/frontend/src/app/chat/copilotkit-overrides.css`:

```css
/* Dark theme overrides for CopilotKit chat UI */
.copilotKitChat {
  --copilot-kit-background-color: rgb(3 7 18); /* gray-950 */
  --copilot-kit-secondary-color: rgb(17 24 39); /* gray-900 */
  --copilot-kit-separator-color: rgb(31 41 55); /* gray-800 */
  --copilot-kit-primary-color: rgb(59 130 246); /* blue-500 */
  --copilot-kit-contrast-color: rgb(243 244 246); /* gray-100 */
  --copilot-kit-secondary-contrast-color: rgb(156 163 175); /* gray-400 */
  --copilot-kit-response-button-background-color: rgb(31 41 55); /* gray-800 */
  --copilot-kit-response-button-color: rgb(209 213 219); /* gray-300 */
}
```

Import it in `chat/page.tsx`:

```tsx
"use client";

import { CopilotChat } from "@copilotkit/react-ui";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center border-b border-gray-800 px-6 py-4">
        <h1 className="text-lg font-semibold text-white">Codebase Agent</h1>
      </header>
      <div className="flex-1 overflow-hidden">
        <CopilotChat
          className="h-full copilotKitChat"
          labels={{
            title: "Codebase Investigation",
            initial: "Ask me anything about the codebase. I'll investigate using search and file retrieval tools to find evidence-backed answers.",
            placeholder: "Ask a question about the codebase...",
          }}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Verify frontend builds**

```bash
cd apps/frontend && npm run build
```

Expected: Build succeeds.

- [ ] **Step 5: Commit**

```bash
git add apps/frontend/src/app/
git commit -m "feat: add CopilotKit chat page with dark theme"
```

---

## Chunk 3: Docker Compose + E2E Verification

### Task 5: Docker Compose updates and E2E verification

**Files:**
- Modify: `compose.yml`

- [ ] **Step 1: Update `compose.yml` — add BACKEND_INTERNAL_URL to frontend**

Add `BACKEND_INTERNAL_URL` to the frontend service environment:

```yaml
  frontend:
    build:
      context: ./apps/frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
    environment:
      NODE_ENV: production
      NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
      BACKEND_INTERNAL_URL: http://backend:8000
    ports:
      - "3000:3000"
    depends_on:
      backend:
        condition: service_healthy
    restart: unless-stopped
```

The key addition is `BACKEND_INTERNAL_URL: http://backend:8000` — this lets the Next.js API route reach the backend over Docker's internal network.

- [ ] **Step 2: Update `.env.example` — add OPENAI_API_KEY reminder**

The agent requires a valid OpenAI API key. Ensure `.env.example` has:

```bash
OPENAI_API_KEY=sk-your-key-here
```

Update the comment to emphasize this is required for chat to work.

- [ ] **Step 3: Build and start services**

```bash
cp .env.example .env
# Edit .env to add your real OPENAI_API_KEY
docker compose up --build -d
```

- [ ] **Step 4: Wait for services to be healthy**

```bash
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 2; done
```

- [ ] **Step 5: Run Alembic migration**

```bash
docker compose exec backend alembic upgrade head
```

- [ ] **Step 6: Verify backend endpoints**

```bash
# Health
curl http://localhost:8000/health
# Expected: {"ok":true}

# CopilotKit endpoint exists (will return error without proper request, but shouldn't 404)
curl -X POST http://localhost:8000/api/copilotkit -H "Content-Type: application/json" -d '{}'
# Expected: some error response (not 404)
```

- [ ] **Step 7: Verify frontend loads and chat page works**

Open `http://localhost:3000` in a browser. It should redirect to `/chat` and show the CopilotKit chat interface with:
- A header "Codebase Agent"
- A chat area with initial message
- An input field for typing questions

If OPENAI_API_KEY is set, try asking a question like "Where is authentication handled?" The agent should respond (tool calls may fail since RAG API isn't running, but the LLM should still produce an answer).

- [ ] **Step 8: Tear down**

```bash
docker compose down
```

- [ ] **Step 9: Commit Docker changes**

```bash
git add compose.yml .env.example
git commit -m "feat: update Docker Compose for CopilotKit streaming chat"
```

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Backend tests | `cd apps/backend && python -m pytest tests/ -v` | 14 PASSED |
| Backend starts | `uvicorn app.main:app` | No import errors |
| Frontend builds | `cd apps/frontend && npm run build` | Build succeeds |
| Health endpoint | `curl http://localhost:8000/health` | `{"ok":true}` |
| CopilotKit endpoint | `POST /api/copilotkit` | Not 404 |
| Frontend loads | `http://localhost:3000` | Redirects to /chat |
| Chat UI visible | `http://localhost:3000/chat` | CopilotKit chat renders |

---

## Architecture Diagram

```
Browser
  │
  ▼
Frontend (Next.js :3000)
  ├─ /chat ──────────────── CopilotChat component
  └─ /api/copilotkit ────── CopilotRuntime + LangGraphHttpAgent
                                │
                                ▼
                        Backend (FastAPI :8000)
                          ├─ /api/copilotkit ── ag-ui-langgraph endpoint
                          │     └── LangGraph Agent (plan→investigate→decide→answer)
                          │           └── RAG tools (semantic_search, get_file)
                          ├─ /api/threads/ ─── CRUD endpoints
                          └─ /health ───────── Health checks
```

---

## Pitfalls

1. **OPENAI_API_KEY at runtime only:** `ChatOpenAI` does NOT validate the API key at construction time. The backend starts fine without it. Actual LLM calls will fail when a user sends a message. This is acceptable for development.
2. **BACKEND_INTERNAL_URL for Docker:** The Next.js API route runs server-side and needs to reach the backend via Docker's internal network (`http://backend:8000`), not the browser-accessible URL.
3. **CopilotKit CSS import:** `@copilotkit/react-ui/styles.css` must be imported for the chat UI to render correctly. Import it in layout.tsx.
4. **CopilotKit package versions:** The `copilotkit`, `ag-ui-langgraph`, `@copilotkit/react-core`, `@copilotkit/react-ui`, and `@copilotkit/runtime` packages are actively developed. Pin to the versions that work during implementation.
5. **CopilotKit API evolves rapidly:** The exact import paths and class names may differ between versions. If the documented imports don't work, check the installed package's actual exports (e.g., `LangGraphHttpAgent` may be at `@copilotkit/runtime/langgraph` instead of `@copilotkit/runtime`). Adapt to whatever the installed version provides.
6. **Dark theme:** CopilotKit ships with a light theme by default. CSS custom properties override the theme. The exact variable names may differ between versions — inspect the rendered DOM if colors look wrong.
6. **`build_graph()` at module level:** The graph is compiled once when `main.py` loads. If the OpenAI API key is missing, this will raise. Consider wrapping in a try/except with a warning for development.
