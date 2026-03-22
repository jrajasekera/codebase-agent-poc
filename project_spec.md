# Codebase Agent POC — Development Spec

## 1. Overview

Build a polished proof-of-concept web application that lets a user ask questions about a large multi-repository codebase and receive grounded, evidence-backed answers from an LLM agent.

The agent must investigate the codebase by calling tools exposed by an existing RAG/code-intelligence system. That RAG system already supports semantic search and structured code exploration operations such as fetching file content, symbols, relationships, and dependency chains.

This project is a **POC meant to sell the concept**, not the final production implementation. The frontend experience matters a lot. The backend should remain simple, reliable, and easy to reason about.

---

## 2. Main Goals

### Primary goals
1. Build a web UI where a user can ask natural-language questions about a codebase.
2. Have an LLM agent iteratively explore the codebase using tool calls until it has enough evidence to answer.
3. Support follow-up questions in the same thread.
4. Show visible agent activity so the user can see that the system is investigating rather than hallucinating.
5. Let the agent generate visual artifacts such as:
   - flowcharts
   - sequence diagrams
   - dependency diagrams
   - architecture summaries
6. Ground answers in evidence from the codebase and show citations/references.
7. Package the app in Docker for easy local startup and demo use.

### Secondary goals
1. Keep architecture modular enough that pieces can be swapped later.
2. Use existing frameworks instead of inventing custom orchestration or chat plumbing.
3. Preserve a clean path from POC to production rewrite.

---

## 3. Non-Goals

These are explicitly out of scope for v1 unless needed for a basic working vertical slice:

1. Full enterprise auth / SSO
2. Multi-tenant production hardening
3. Fine-grained permissions across multiple organizations
4. Advanced deployment infrastructure beyond Docker Compose
5. Full self-hosting of observability tooling
6. Rich collaborative editing
7. High-scale optimization
8. Direct integration of every possible RAG API capability
9. Building a custom diagram engine from scratch

---

## 4. Product Concept

The user interacts with a chat assistant inside a polished web app.

When the user asks a question, the agent:
1. plans how to investigate
2. calls tools to inspect the codebase
3. follows relationships, symbols, files, or dependencies as needed
4. determines when it has enough evidence
5. returns an answer with citations
6. optionally produces a visual artifact such as a Mermaid diagram

The app should feel more like an **agentic code investigation workspace** than a plain chatbot.

---

## 5. Selected Stack

### Frontend
- Next.js
- React
- CopilotKit
- AG-UI
- Mermaid

### Backend
- FastAPI

### Agent orchestration
- LangGraph

### Observability
- LangSmith

### Tool contract
- MCP server interface wrapping the existing RAG API

### Persistence
- Postgres

### Local packaging / runtime
- Docker Compose

---

## 6. Why These Choices Were Made

### Next.js + React
Chosen for a modern, flexible frontend with strong ecosystem support and good developer ergonomics. Useful for building a polished demo UI quickly.

### CopilotKit
Chosen because this is a **POC with sales/demo value**. We want richer agent-native UI patterns than a plain chat box. CopilotKit is a better fit than a minimal chat SDK because it supports more agent-centric and generative UI patterns.

### AG-UI
Chosen to support a clean event-driven interface between the backend agent and the frontend. This helps with streaming intermediate activity, tool status, and structured artifacts.

### Mermaid
Chosen because it provides a fast, practical way to generate diagrams from text. This is ideal for a POC. The agent can output Mermaid definitions instead of directly generating custom graphics.

### FastAPI
Chosen because it is simple, productive, and well-suited to Python backends, SSE streaming, typed schemas, and agent APIs.

### LangGraph
Chosen because the agent’s job is not one-shot retrieval. It needs to:
- investigate
- branch
- revisit context
- stop when sufficient evidence is found

This is a good fit for stateful workflow orchestration.

### LangSmith
Chosen for tracing and observability. For a POC, debugging agent behavior is crucial. We want to inspect:
- tool calls
- search paths
- reasoning steps at the workflow level
- where failures happen

### MCP wrapper over the existing RAG API
Chosen to create a stable, portable tool contract. The agent should see a clean tool surface rather than talking directly to the raw RAG API details. This also reduces lock-in and improves future interoperability.

### Postgres
Chosen as the canonical persistence layer for:
- threads
- messages
- artifacts
- citations
- saved investigation state

### Docker Compose
Chosen because this is the right level of packaging for a POC. We do **not** want one giant container. We want a small multi-container app:
- frontend
- backend
- postgres

The MCP wrapper should live inside the backend for now to keep the system simple.

---

## 7. High-Level Architecture

### Runtime topology
- `frontend` container
  - Next.js app
  - chat UI
  - evidence UI
  - diagram rendering
- `backend` container
  - FastAPI API
  - LangGraph workflow
  - MCP wrapper client/server layer for RAG tools
  - thread/message/artifact persistence
- `postgres` container
  - persistent application data

### External services
- LangSmith
- existing RAG service

### Request flow
1. User sends question from frontend.
2. Frontend opens streamed chat run to backend.
3. Backend starts/continues a thread.
4. LangGraph agent plans investigation.
5. Agent uses MCP tools to explore codebase.
6. Backend streams events to frontend:
   - planning
   - searches
   - files inspected
   - tool outputs
   - artifact generation
7. Agent returns final answer with citations and optional artifacts.
8. Backend persists the run state, messages, and artifacts.
9. Frontend renders answer, evidence panel, and any diagrams.

---

## 8. Core User Experience Requirements

### Chat experience
The app must support:
- starting a new thread
- continuing an existing thread
- follow-up questions with prior context
- streaming assistant output
- visible tool activity

### Investigation transparency
The UI should make it obvious that the agent is doing work. Show:
- search queries
- files opened
- symbols inspected
- dependency/call chains followed
- diagrams generated

### Evidence visibility
The user should be able to inspect the evidence behind an answer. Show:
- referenced files
- symbols
- short snippets or summaries
- links or identifiers for retrieved code entities

### Artifact rendering
The frontend should render generated Mermaid diagrams in a dedicated artifact panel or inline card.

### Demo polish
The interface should look high quality. This matters because the project is a POC that needs to impress stakeholders.

---

## 9. Functional Requirements

### FR-1: Ask codebase questions
The user can ask questions such as:
- "Where is authentication handled?"
- "How does a request flow from frontend A to service B?"
- "What calls this function?"
- "Show me the dependency path between module X and service Y"

### FR-2: Iterative agent exploration
The agent must be able to perform multi-step investigation before answering.

### FR-3: Follow-up support
The user must be able to ask follow-up questions in the same thread and have the agent build on previous context.

### FR-4: Grounded answers
Answers should be based on tool-retrieved evidence, not ungrounded speculation.

### FR-5: Visual artifact generation
The agent should be able to generate Mermaid diagrams when useful.

### FR-6: Persist conversation history
Threads and messages must be stored in Postgres.

### FR-7: Persist artifacts
Generated diagrams and other structured artifacts must be stored.

### FR-8: Streaming
The backend should stream events/responses to the frontend.

---

## 10. Agent Requirements

### Agent behavior
The agent should:
1. understand the user question
2. create a brief internal investigation plan
3. use tools to retrieve evidence
4. decide whether more investigation is needed
5. produce final answer and artifacts

### Agent principles
- Prefer evidence over guesswork
- Stop when sufficient context is found
- Use a small, reliable tool surface
- Avoid redundant tool calls where possible
- Preserve citations/references as evidence accumulates

### Agent workflow shape
Recommended LangGraph node pattern:
1. `plan`
2. `investigate`
3. `decide`
4. `answer`

Optional future nodes:
- `artifact_generation`
- `retry/recover`
- `human_review`

### Follow-up handling
Follow-up questions should reuse thread context, but the agent should still be free to perform new retrieval/investigation as needed.

---

## 11. MCP Tool Surface

The coding agent should implement a **small, opinionated MCP-facing tool layer** over the existing RAG API. The list below is a very rough draft of the tools; it's conceptually correct but the specifics may change.

Initial tools:
- `semantic_search`
- `get_file`
- `get_symbol`
- `get_symbol_references`
- `get_callers`
- `get_callees`
- `get_dependency_chain`
- `get_neighbors`
- `list_service_boundaries`
- `get_chunk_context`

Optional helper tool:
- `render_diagram`

### Tool design guidance
- Keep tool inputs typed and explicit
- Return structured JSON
- Normalize raw RAG responses into stable tool schemas
- Hide RAG API quirks behind the wrapper

---

## 12. Diagram Generation Requirements

### Goal
Allow the agent to generate diagrams that help explain the codebase.

### Format
Use Mermaid as the initial artifact format.

### Supported diagram types
- flowchart
- sequence diagram
- dependency graph
- service interaction diagram
- call flow diagram

### Suggested artifact schema
Each diagram artifact should include:
- `id`
- `type` = `mermaid`
- `title`
- `diagram_type`
- `mermaid_source`
- `summary`
- `citations`
- `created_at`

### Important constraint
Do not build a custom visual diagram system for v1. Use Mermaid rendering in the frontend.

---

## 13. Persistence Requirements

Use Postgres for canonical app state.

### Entities to persist
- threads
- messages
- artifacts
- citations
- run metadata

### Minimum useful models
#### Thread
- `id`
- `title`
- `created_at`
- `updated_at`

#### Message
- `id`
- `thread_id`
- `role`
- `content`
- `created_at`

#### Artifact
- `id`
- `thread_id`
- `message_id`
- `type`
- `title`
- `payload_json`
- `created_at`

#### Citation
- `id`
- `artifact_id` or `message_id`
- `source_type`
- `source_identifier`
- `label`
- `metadata_json`

---

## 14. API Requirements

### Backend endpoints
Minimum target routes:

- `GET /health`
- `POST /api/chat/stream`
- `GET /api/threads`
- `GET /api/threads/{thread_id}`
- `POST /api/threads/{thread_id}/messages`
- `GET /api/threads/{thread_id}/artifacts`

### Streaming contract
The backend should stream structured events suitable for AG-UI/CopilotKit integration.

Examples of streamed event categories:
- `run_started`
- `planning`
- `tool_call_started`
- `tool_call_completed`
- `artifact_created`
- `assistant_delta`
- `answer_completed`
- `run_failed`

---

## 15. Repo Structure

Use this as the default monorepo layout:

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
│  │  ├─ next.config.mjs
│  │  ├─ public/
│  │  └─ src/
│  │     ├─ app/
│  │     ├─ components/
│  │     └─ lib/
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
│        ├─ agent/
│        ├─ tools/
│        ├─ db/
│        └─ schemas/
````

---

## 16. Containerization Requirements

### Important rule

Do **not** put the entire app into one giant container.

Use Docker Compose with these services:

* `frontend`
* `backend`
* `postgres`

### POC simplification

Do **not** create a separate `mcp` service yet. Keep the MCP wrapper inside the backend for now.

### External dependency assumption

The existing RAG service may run outside Compose initially. The backend should connect to it via environment variable configuration.

---

## 17. Engineering Principles for the Coding Agent

1. **Prioritize a vertical slice first**

   * one end-to-end chat flow
   * one thread
   * one working tool call
   * one visible artifact path

2. **Keep backend boring**

   * straightforward FastAPI routes
   * typed schemas
   * minimal framework complexity beyond LangGraph where needed

3. **Keep frontend impressive**

   * polished layout
   * visible run activity
   * evidence cards
   * artifact rendering

4. **Preserve clean seams**

   * tool wrapper separated from agent logic
   * persistence separated from API routes
   * artifact rendering separated from chat logic

5. **Do not overbuild**

   * this is a POC
   * optimize for working demo value
   * avoid speculative abstractions

6. **Prefer structured outputs**

   * typed tool responses
   * typed artifact payloads
   * clear event contracts

7. **Ground everything**

   * answers should reference evidence
   * diagrams should be based on retrieved evidence
   * avoid unsupported claims

---

## 18. Recommended Implementation Order

### Phase 1: Skeleton

* repo scaffolding
* Dockerfiles
* Compose
* frontend shell
* backend shell
* health route
* DB connection

### Phase 2: Persistence

* thread/message/artifact models
* migrations
* basic thread/message routes

### Phase 3: Agent core

* LangGraph state
* simple plan/investigate/answer loop
* one or two working MCP tools

### Phase 4: Streaming chat

* `POST /api/chat/stream`
* frontend streaming integration
* visible run progress

### Phase 5: Evidence UI

* evidence panel
* file/symbol references
* retrieved context display

### Phase 6: Diagram artifacts

* Mermaid artifact schema
* backend artifact creation
* frontend Mermaid rendering

### Phase 7: Demo polish

* layout refinement
* run step visualization
* better artifact cards
* loading and empty states

---

## 19. Acceptance Criteria

The POC is successful when all of the following are true:

1. The app runs locally with Docker Compose.
2. A user can open the web UI and ask a codebase question.
3. The backend uses the agent workflow to call at least one real RAG-backed tool.
4. The user can see intermediate investigation activity.
5. The user receives a final answer grounded in retrieved evidence.
6. The user can ask a follow-up in the same thread.
7. The agent can generate and display at least one Mermaid diagram.
8. Threads/messages/artifacts are persisted in Postgres.
9. The overall UI looks polished enough for a stakeholder demo.

---

## 20. Future Production Notes

These are not required for the POC, but the code should avoid making them impossible later:

* split MCP wrapper into its own service if needed
* add auth and access control
* support multiple codebases / tenants
* improve evaluation and testing
* add caching and performance optimization
* use a reverse proxy and single-domain deployment
* replace POC-specific shortcuts with hardened service contracts

---

## 21. Final Guidance to the Coding Agent

Build this project as a **high-value demo with a disciplined architecture**.

The correct balance is:

* **flashy frontend**
* **boring backend**
* **small reliable tool surface**
* **evidence-backed agent behavior**

Do not spend time inventing custom infrastructure where mature tools already exist.

The most important things to get right are:

1. the end-to-end vertical slice
2. visible agent investigation
3. grounded answers
4. compelling artifact generation
5. polished UI for demo impact

