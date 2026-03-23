# Phase 5: Evidence UI — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an evidence sidebar panel alongside the chat that displays the agent's investigation activity (plan, tool calls, search results, file contents) using CopilotKit's coagent state rendering.

**Architecture:** Two-column layout — CopilotChat on the left (~2/3), evidence panel on the right (~1/3). The evidence panel reads from the agent's actual state via CopilotKit's `useCoagentStateRender` hook, which provides real-time access to `state.evidence` and `state.plan` from the backend LangGraph agent. This avoids building a parallel client-side evidence tracker. On mobile, a toggle button shows/hides the panel.

**Tech Stack:** React 19, CopilotKit hooks (`useCoagentStateRender`), Tailwind CSS v4

---

## File Structure

### Create
- `apps/frontend/src/lib/types.ts` — EvidenceItem type definition
- `apps/frontend/src/components/panels/EvidencePanel.tsx` — Evidence sidebar
- `apps/frontend/src/components/panels/EvidenceCard.tsx` — Expandable evidence card

### Modify
- `apps/frontend/src/app/chat/page.tsx` — Two-column layout with coagent state rendering

---

## Chunk 1: Types + Evidence Components

### Task 1: Types and evidence card

**Files:**
- Create: `apps/frontend/src/lib/types.ts`
- Create: `apps/frontend/src/components/panels/EvidenceCard.tsx`

- [ ] **Step 1: Create `src/lib/types.ts`**

```typescript
/** Matches the evidence dict shape from the backend AgentState */
export interface EvidenceItem {
  tool: string;
  args: Record<string, unknown>;
  result: string;
}
```

- [ ] **Step 2: Create `src/components/panels/EvidenceCard.tsx`**

```tsx
"use client";

import { useState } from "react";
import type { EvidenceItem } from "@/lib/types";

const TOOL_CONFIG: Record<string, { icon: string; label: string }> = {
  semantic_search: { icon: "🔍", label: "Search" },
  get_file: { icon: "📄", label: "File" },
};

function formatArgs(args: Record<string, unknown>): string {
  const val = args.query || args.file_path || Object.values(args)[0];
  return typeof val === "string" ? val : JSON.stringify(val);
}

export default function EvidenceCard({ item }: { item: EvidenceItem }) {
  const [expanded, setExpanded] = useState(false);
  const config = TOOL_CONFIG[item.tool] ?? { icon: "🔧", label: item.tool };

  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900/50 overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center gap-2 px-3 py-2.5 text-left hover:bg-gray-800/50 transition-colors"
      >
        <span className="text-sm">{config.icon}</span>
        <span className="text-sm font-medium text-gray-200">{config.label}</span>
        <span className="flex-1 truncate text-xs text-gray-500">
          {formatArgs(item.args)}
        </span>
        <span className="text-xs text-gray-600">{expanded ? "▲" : "▼"}</span>
      </button>
      {expanded && item.result && (
        <div className="border-t border-gray-800 px-3 py-2">
          <pre className="max-h-64 overflow-auto whitespace-pre-wrap text-xs text-gray-400 leading-relaxed">
            {item.result}
          </pre>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Create `src/components/panels/EvidencePanel.tsx`**

```tsx
"use client";

import type { EvidenceItem } from "@/lib/types";
import EvidenceCard from "./EvidenceCard";

interface EvidencePanelProps {
  plan: string;
  evidence: EvidenceItem[];
}

export default function EvidencePanel({ plan, evidence }: EvidencePanelProps) {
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
        {!plan && evidence.length === 0 && (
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

- [ ] **Step 4: Remove `.gitkeep` files from panels/ and lib/**

```bash
rm -f apps/frontend/src/components/panels/.gitkeep apps/frontend/src/lib/.gitkeep apps/frontend/src/components/chat/.gitkeep
```

- [ ] **Step 5: Commit**

```bash
git add apps/frontend/src/lib/ apps/frontend/src/components/
git commit -m "feat: add EvidencePanel and EvidenceCard components with types"
```

---

## Chunk 2: Chat Page Layout with Coagent State

### Task 2: Two-column layout with agent state rendering

**Files:**
- Modify: `apps/frontend/src/app/chat/page.tsx`

- [ ] **Step 1: Replace `src/app/chat/page.tsx` with two-column layout**

The key integration: use CopilotKit's `useCoagentStateRender` hook to access the backend agent's state in real-time. This hook provides `state.evidence` and `state.plan` from the LangGraph agent without building a parallel client-side tracker.

```tsx
"use client";

import { useState } from "react";
import { CopilotChat } from "@copilotkit/react-ui";
import { useCoagentStateRender } from "@copilotkit/react-core";
import EvidencePanel from "@/components/panels/EvidencePanel";
import type { EvidenceItem } from "@/lib/types";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  const [showEvidence, setShowEvidence] = useState(false);
  const [plan, setPlan] = useState("");
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);

  // Subscribe to the agent's state updates
  useCoagentStateRender({
    name: "codebase_agent",
    render: ({ state }) => {
      // Update local state from agent state
      if (state?.plan) setPlan(state.plan as string);
      if (state?.evidence) setEvidence(state.evidence as EvidenceItem[]);
      return null; // No inline rendering needed
    },
  });

  return (
    <div className="flex h-screen flex-col">
      {/* Header */}
      <header className="flex items-center justify-between border-b border-gray-800 px-6 py-3">
        <h1 className="text-lg font-semibold text-white">Codebase Agent</h1>
        <button
          onClick={() => setShowEvidence(!showEvidence)}
          className="rounded-lg border border-gray-700 px-3 py-1.5 text-xs text-gray-400 hover:bg-gray-800 hover:text-gray-200 transition-colors lg:hidden"
        >
          {showEvidence ? "Hide Evidence" : "Show Evidence"}
        </button>
      </header>

      {/* Main content */}
      <div className="flex flex-1 overflow-hidden">
        {/* Chat */}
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

        {/* Evidence sidebar — visible on desktop, toggleable on mobile */}
        <div
          className={`w-80 flex-shrink-0 border-l border-gray-800 ${
            showEvidence ? "block" : "hidden"
          } lg:block`}
        >
          <EvidencePanel plan={plan} evidence={evidence} />
        </div>
      </div>
    </div>
  );
}
```

**CRITICAL adaptation note:** The `useCoagentStateRender` hook may have a different API in the installed CopilotKit version (1.54.0). Check the actual exports:

```bash
cd apps/frontend && node -e "try { const m = require('@copilotkit/react-core'); console.log(Object.keys(m).filter(k => k.toLowerCase().includes('coagent') || k.toLowerCase().includes('agent')).join('\n')); } catch(e) { console.log(e.message); }"
```

If `useCoagentStateRender` is not available, try these alternatives:
- `useCoAgentStateRender` (different casing)
- Import from `@copilotkit/react-core/v2`
- `useAgentState` or similar hook

If NO coagent state hook exists in this version, fall back to a simpler approach: create a custom React state that's updated from the CopilotKit messages. The implementing agent should check the installed package exports and adapt.

- [ ] **Step 2: Verify frontend builds**

```bash
cd apps/frontend && npm run build && npm run lint
```

Expected: Both pass.

- [ ] **Step 3: Commit**

```bash
git add apps/frontend/src/app/chat/page.tsx
git commit -m "feat: add two-column layout with coagent state evidence sidebar"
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
- Two-column layout visible on desktop (chat left, evidence panel right)
- On mobile viewport: evidence panel hidden, toggle button visible in header
- Evidence panel shows empty state: "Evidence will appear here..."
- If OPENAI_API_KEY is set: send a question, agent's plan should appear in evidence panel, tool calls should appear as evidence cards

- [ ] **Step 3: Tear down**

```bash
docker compose down
```

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Frontend builds | `npm run build` | Success |
| Frontend lints | `npm run lint` | No errors |
| Backend tests | `python -m pytest tests/ -v` | 14 PASSED |
| Two-column layout | Browser desktop | Chat + Evidence panel |
| Mobile toggle | Browser mobile | Toggle shows/hides evidence |
| Evidence empty state | No activity | Placeholder message |

---

## Pitfalls

1. **`useCoagentStateRender` API uncertainty:** CopilotKit's API evolves rapidly. The hook name and signature may differ. Check the installed package's actual exports. Try `@copilotkit/react-core/v2` subpath if the main export doesn't have it.
2. **Agent state shape:** The backend `AgentState.evidence` is `list[dict]` with keys `tool`, `args`, `result`. The `plan` is a `str`. The frontend types should match this exactly.
3. **`@/` import alias:** Requires `tsconfig.json` to have `paths: { "@/*": ["./src/*"] }`. Check this exists; `create-next-app` usually sets it up.
4. **CopilotKit re-renders:** The `render` callback in `useCoagentStateRender` may fire frequently. Using `setPlan`/`setEvidence` is fine since React batches state updates and skips no-op updates for identical values.
5. **Evidence persistence across messages:** The agent state resets per invocation. Evidence from previous questions won't appear. This is expected for Phase 5 — persistence comes later.
