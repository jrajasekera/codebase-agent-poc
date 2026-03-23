# Phase 6: Diagram Artifacts — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable the agent to generate Mermaid diagrams and render them in the frontend evidence panel.

**Architecture:** Backend: add `artifacts` to AgentState, update answer prompt to encourage diagrams, extract ```mermaid blocks from LLM response into artifacts. Frontend: install `mermaid` package, create MermaidDiagram renderer, display artifacts in the evidence panel via coagent state.

**Tech Stack:** Mermaid.js (frontend), regex extraction (backend), CopilotKit coagent state

---

## File Structure

### Create
- `apps/frontend/src/components/artifacts/MermaidDiagram.tsx` — Renders Mermaid source to SVG
- `apps/frontend/src/components/artifacts/ArtifactCard.tsx` — Wraps an artifact with title + diagram

### Modify
- `apps/backend/app/agent/state.py` — Add `artifacts` field
- `apps/backend/app/agent/prompts.py` — Update ANSWER_SYSTEM_PROMPT for diagrams
- `apps/backend/app/agent/nodes/answer.py` — Extract mermaid blocks into artifacts
- `apps/frontend/package.json` — Add mermaid dependency
- `apps/frontend/src/lib/types.ts` — Add ArtifactItem type
- `apps/frontend/src/components/panels/EvidencePanel.tsx` — Add artifacts section
- `apps/frontend/src/app/chat/page.tsx` — Pass artifacts from coagent state

---

## Chunk 1: Backend Artifact Support

### Task 1: Backend — state, prompts, answer node

**Files:**
- Modify: `apps/backend/app/agent/state.py`
- Modify: `apps/backend/app/agent/prompts.py`
- Modify: `apps/backend/app/agent/nodes/answer.py`

- [ ] **Step 1: Add `artifacts` field to `state.py`**

Add after the `decision` field:

```python
    # Generated artifacts (diagrams, etc.) — append-only
    artifacts: Annotated[list[dict], operator.add]
```

- [ ] **Step 2: Update `ANSWER_SYSTEM_PROMPT` in `prompts.py`**

Replace the current prompt with:

```python
ANSWER_SYSTEM_PROMPT = """\
You are a codebase expert providing grounded answers based on evidence from tool calls.

Rules:
1. Only cite evidence you actually found — never fabricate references
2. Reference specific files, functions, and code when possible
3. If evidence is insufficient, say so honestly
4. Structure your answer clearly with relevant code references
5. Keep the answer concise but complete

When it would help explain the answer, include a Mermaid diagram using a fenced code block:

```mermaid
flowchart TD
    A[Component] --> B[Dependency]
```

Use diagrams for: request flows, dependency chains, architecture overviews, call graphs.
Supported types: flowchart, sequenceDiagram, classDiagram, graph."""
```

- [ ] **Step 3: Update `answer.py` to extract mermaid artifacts**

Replace the full file content:

```python
import re

from langchain_core.messages import SystemMessage

from app.agent.prompts import ANSWER_SYSTEM_PROMPT
from app.agent.state import AgentState

_MERMAID_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)

_DIAGRAM_TYPES = {
    "sequencediagram": "sequence",
    "classdiagram": "class",
    "graph": "flowchart",
    "flowchart": "flowchart",
    "erdiagram": "er",
    "gantt": "gantt",
    "statediagram": "state",
}


def _detect_diagram_type(source: str) -> str:
    first_line = source.strip().split("\n")[0].strip().lower()
    for prefix, dtype in _DIAGRAM_TYPES.items():
        if first_line.startswith(prefix):
            return dtype
    return "flowchart"


def _extract_mermaid_artifacts(text: str) -> list[dict]:
    artifacts = []
    for i, match in enumerate(_MERMAID_RE.finditer(text)):
        source = match.group(1).strip()
        artifacts.append(
            {
                "type": "mermaid",
                "title": f"Diagram {i + 1}",
                "diagram_type": _detect_diagram_type(source),
                "mermaid_source": source,
            }
        )
    return artifacts


def make_answer_node(model):
    """Create the answer node with the given model."""

    async def answer_node(state: AgentState) -> dict:
        evidence_text = "\n\n".join(
            f"### {e['tool']}({e['args']})\n```\n{e['result'][:3000]}\n```"
            for e in state.get("evidence", [])
        )

        response = await model.ainvoke(
            [
                SystemMessage(
                    content=(
                        f"{ANSWER_SYSTEM_PROMPT}\n\n"
                        f"## Evidence Gathered\n{evidence_text or 'No evidence was gathered.'}"
                    )
                ),
                ("human", state["question"]),
            ]
        )

        artifacts = _extract_mermaid_artifacts(response.content)

        # Strip mermaid blocks from the answer text so the chat shows clean text
        # (diagrams are rendered in the evidence panel instead)
        clean_answer = _MERMAID_RE.sub("", response.content).strip()

        return {
            "answer": clean_answer,
            "artifacts": artifacts,
            "messages": [response],
        }

    return answer_node
```

- [ ] **Step 4: Update agent tests — add `artifacts` to initial state + extraction tests**

In `apps/backend/tests/test_agent.py`:

1. Update both test functions' `ainvoke` calls to include `"artifacts": []` in the initial state dict.

2. Add extraction unit tests:

```python
from app.agent.nodes.answer import _extract_mermaid_artifacts


def test_extract_mermaid_single():
    text = "Here is the flow:\n```mermaid\nflowchart TD\n    A --> B\n```\nEnd."
    artifacts = _extract_mermaid_artifacts(text)
    assert len(artifacts) == 1
    assert artifacts[0]["type"] == "mermaid"
    assert artifacts[0]["diagram_type"] == "flowchart"
    assert "A --> B" in artifacts[0]["mermaid_source"]


def test_extract_mermaid_multiple():
    text = "```mermaid\nflowchart TD\n    A --> B\n```\nAnd:\n```mermaid\nsequenceDiagram\n    A->>B: Hello\n```"
    artifacts = _extract_mermaid_artifacts(text)
    assert len(artifacts) == 2
    assert artifacts[0]["diagram_type"] == "flowchart"
    assert artifacts[1]["diagram_type"] == "sequence"


def test_extract_mermaid_none():
    artifacts = _extract_mermaid_artifacts("No diagrams here.")
    assert artifacts == []
```

- [ ] **Step 5: Run tests**

```bash
cd apps/backend && python -m pytest tests/ -v
```

Expected: 17 PASSED (14 existing + 3 new extraction tests).

- [ ] **Step 6: Run ruff + pyright**

```bash
cd apps/backend && ruff format . && ruff check --fix . && uv run pyright
```

- [ ] **Step 7: Commit**

```bash
git add apps/backend/app/agent/ apps/backend/tests/test_agent.py
git commit -m "feat: add artifact extraction — parse mermaid blocks from agent answers"
```

---

## Chunk 2: Frontend Mermaid Rendering

### Task 2: Frontend — mermaid package + components + integration

**Files:**
- Modify: `apps/frontend/package.json` (npm install)
- Create: `apps/frontend/src/components/artifacts/MermaidDiagram.tsx`
- Create: `apps/frontend/src/components/artifacts/ArtifactCard.tsx`
- Modify: `apps/frontend/src/lib/types.ts`
- Modify: `apps/frontend/src/components/panels/EvidencePanel.tsx`
- Modify: `apps/frontend/src/app/chat/page.tsx`

- [ ] **Step 1: Install mermaid**

```bash
cd apps/frontend && npm install mermaid
```

- [ ] **Step 2: Add ArtifactItem type to `src/lib/types.ts`**

Append to the file:

```typescript
/** Matches the artifact dict shape from the backend AgentState */
export interface ArtifactItem {
  type: string;
  title: string;
  diagram_type: string;
  mermaid_source: string;
}
```

- [ ] **Step 3: Create `src/components/artifacts/MermaidDiagram.tsx`**

```tsx
"use client";

import { useEffect, useId, useRef, useState } from "react";

interface MermaidDiagramProps {
  source: string;
}

export default function MermaidDiagram({ source }: MermaidDiagramProps) {
  const id = useId();
  const containerRef = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    import("mermaid").then(({ default: mermaid }) => {
      if (cancelled) return;

      mermaid.initialize({
        startOnLoad: false,
        theme: "dark",
        themeVariables: {
          darkMode: true,
          primaryColor: "#3b82f6",
          primaryTextColor: "#e5e7eb",
          primaryBorderColor: "#4b5563",
          lineColor: "#6b7280",
          secondaryColor: "#1f2937",
          tertiaryColor: "#111827",
        },
      });

      const renderId = `mermaid-${id.replace(/:/g, "-")}`;
      mermaid
        .render(renderId, source)
        .then(({ svg }) => {
          if (!cancelled && containerRef.current) {
            containerRef.current.innerHTML = svg;
          }
        })
        .catch((err) => {
          if (!cancelled) setError(String(err));
        });
    });

    return () => {
      cancelled = true;
    };
  }, [source, id]);

  if (error) {
    return (
      <div className="rounded border border-red-800 bg-red-950/50 p-3">
        <p className="text-xs font-medium text-red-400">Failed to render diagram</p>
        <pre className="mt-1 text-xs text-red-500/70 whitespace-pre-wrap">{source}</pre>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className="overflow-auto rounded bg-gray-900 p-2 [&_svg]:max-w-full"
    />
  );
}
```

- [ ] **Step 4: Create `src/components/artifacts/ArtifactCard.tsx`**

```tsx
"use client";

import { useState } from "react";
import type { ArtifactItem } from "@/lib/types";
import MermaidDiagram from "./MermaidDiagram";

export default function ArtifactCard({ artifact }: { artifact: ArtifactItem }) {
  const [showSource, setShowSource] = useState(false);

  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900/50 overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <span className="text-sm">📊</span>
          <span className="text-sm font-medium text-gray-200">
            {artifact.title}
          </span>
          <span className="text-xs text-gray-500">{artifact.diagram_type}</span>
        </div>
        <button
          onClick={() => setShowSource(!showSource)}
          className="text-xs text-gray-500 hover:text-gray-300"
        >
          {showSource ? "Diagram" : "Source"}
        </button>
      </div>
      <div className="p-2">
        {showSource ? (
          <pre className="max-h-48 overflow-auto whitespace-pre-wrap text-xs text-gray-400 p-2">
            {artifact.mermaid_source}
          </pre>
        ) : (
          <MermaidDiagram source={artifact.mermaid_source} />
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Remove `.gitkeep` from artifacts/**

```bash
rm -f apps/frontend/src/components/artifacts/.gitkeep
```

- [ ] **Step 6: Update `src/components/panels/EvidencePanel.tsx` — add artifacts section**

Add `ArtifactItem` import and artifacts prop + rendering:

```tsx
"use client";

import type { ArtifactItem, EvidenceItem } from "@/lib/types";
import ArtifactCard from "@/components/artifacts/ArtifactCard";
import EvidenceCard from "./EvidenceCard";

interface EvidencePanelProps {
  plan: string;
  evidence: EvidenceItem[];
  artifacts: ArtifactItem[];
}

export default function EvidencePanel({
  plan,
  evidence,
  artifacts,
}: EvidencePanelProps) {
  return (
    <div className="flex h-full flex-col bg-gray-950">
      <div className="border-b border-gray-800 px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-500">
          Investigation
        </h2>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Plan section */}
        {plan && (
          <div className="rounded-lg border border-gray-800 bg-gray-900/50 p-3">
            <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-gray-500">
              Plan
            </h3>
            <p className="text-sm text-gray-300 whitespace-pre-wrap">{plan}</p>
          </div>
        )}

        {/* Artifacts section */}
        {artifacts.length > 0 && (
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
              Diagrams ({artifacts.length})
            </h3>
            <div className="space-y-2">
              {artifacts.map((artifact, i) => (
                <ArtifactCard key={`artifact-${i}`} artifact={artifact} />
              ))}
            </div>
          </div>
        )}

        {/* Evidence section */}
        {evidence.length > 0 && (
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
              Evidence ({evidence.length})
            </h3>
            <div className="space-y-2">
              {evidence.map((item, i) => (
                <EvidenceCard key={`${item.tool}-${i}`} item={item} />
              ))}
            </div>
          </div>
        )}

        {/* Empty state */}
        {!plan && evidence.length === 0 && artifacts.length === 0 && (
          <div className="flex h-full items-center justify-center">
            <p className="text-center text-sm text-gray-600">
              Evidence will appear here as the agent investigates your question.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 7: Update `src/app/chat/page.tsx` — pass artifacts from coagent state**

Update the state management and coagent render to include artifacts:

```tsx
"use client";

import { useState } from "react";
import { CopilotChat } from "@copilotkit/react-ui";
import { useCoAgentStateRender } from "@copilotkit/react-core";
import EvidencePanel from "@/components/panels/EvidencePanel";
import type { ArtifactItem, EvidenceItem } from "@/lib/types";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  const [showEvidence, setShowEvidence] = useState(false);
  const [plan, setPlan] = useState("");
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [artifacts, setArtifacts] = useState<ArtifactItem[]>([]);

  useCoAgentStateRender({
    name: "codebase_agent",
    render: ({ state }) => {
      if (state?.plan) setPlan(state.plan as string);
      if (state?.evidence) setEvidence(state.evidence as EvidenceItem[]);
      if (state?.artifacts) setArtifacts(state.artifacts as ArtifactItem[]);
      return null;
    },
  });

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-gray-800 px-6 py-3">
        <h1 className="text-lg font-semibold text-white">Codebase Agent</h1>
        <button
          onClick={() => setShowEvidence(!showEvidence)}
          className="rounded-lg border border-gray-700 px-3 py-1.5 text-xs text-gray-400 hover:bg-gray-800 hover:text-gray-200 transition-colors lg:hidden"
        >
          {showEvidence ? "Hide Evidence" : "Show Evidence"}
        </button>
      </header>
      <div className="flex flex-1 overflow-hidden">
        <div className="flex-1 min-w-0">
          <CopilotChat
            className="h-full copilotKitChat"
            labels={{
              title: "Codebase Investigation",
              initial:
                "Ask me anything about the codebase. I'll investigate using search and file retrieval tools to find evidence-backed answers.",
              placeholder: "Ask a question about the codebase...",
            }}
          />
        </div>
        <div
          className={`w-80 flex-shrink-0 border-l border-gray-800 ${
            showEvidence ? "block" : "hidden"
          } lg:block`}
        >
          <EvidencePanel plan={plan} evidence={evidence} artifacts={artifacts} />
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 8: Verify frontend builds and lints**

```bash
cd apps/frontend && npm run build && npm run lint
```

- [ ] **Step 9: Commit**

```bash
git add apps/frontend/
git commit -m "feat: add Mermaid diagram rendering in evidence panel"
```

---

### Task 3: E2E verification

- [ ] **Step 1: Build and run**

```bash
docker compose up --build -d
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 2; done
docker compose exec backend alembic upgrade head
```

- [ ] **Step 2: Verify in browser**

Open `http://localhost:3000/chat`:
- Two-column layout with evidence panel
- If OPENAI_API_KEY is set: ask a question that would benefit from a diagram, like "Show me the architecture of the backend". The agent should include a Mermaid diagram in its answer, which appears rendered in the evidence panel.

- [ ] **Step 3: Tear down**

```bash
docker compose down
```

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Backend tests | `python -m pytest tests/ -v` | 17 PASSED |
| Ruff/pyright | `ruff check . && uv run pyright` | Clean |
| Frontend builds | `npm run build` | Success |
| Frontend lints | `npm run lint` | No errors |
| Evidence panel | Browser | Plan + Artifacts + Evidence sections |
| Mermaid rendering | Send diagram question | SVG diagram in evidence panel |
| Source toggle | Click "Source" button | Shows raw mermaid source |

---

## Pitfalls

1. **Mermaid dynamic import:** Mermaid is a large library (~2MB). Using `import("mermaid")` loads it lazily on first use, keeping the initial bundle small.
2. **Mermaid unique IDs:** Each `mermaid.render()` call needs a unique ID. Using React's `useId()` with sanitization provides this.
3. **Dark theme:** Mermaid's `theme: "dark"` + custom `themeVariables` ensures diagrams match the app's color scheme.
4. **Error handling:** Invalid mermaid syntax shows the raw source with an error message instead of crashing.
5. **Regex extraction:** The `_MERMAID_RE` pattern matches ```mermaid ... ``` blocks in the LLM's markdown response. The LLM naturally outputs these when asked for diagrams.
6. **`artifacts` in initial state:** Tests must include `"artifacts": []` in the initial state dict passed to `graph.ainvoke()`.
