"use client";

import { useEffect, useRef, useState } from "react";
import { useCoAgentStateRender } from "@copilotkit/react-core";
import { CopilotChat } from "@copilotkit/react-ui";
import EvidencePanel from "@/components/panels/EvidencePanel";
import MermaidAutoRenderer from "@/components/chat/MermaidAutoRenderer";
import SmoothMessage from "@/components/chat/SmoothMessage";
import type { ArtifactItem, EvidenceItem } from "@/lib/types";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  const [showEvidence, setShowEvidence] = useState(false);
  const [plan, setPlan] = useState("");
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [artifacts, setArtifacts] = useState<ArtifactItem[]>([]);
  const [isActive, setIsActive] = useState(false);

  useCoAgentStateRender({
    name: "codebase_agent",
    render: ({ state }) => {
      if (state?.plan) setPlan(state.plan as string);
      if (state?.evidence) setEvidence(state.evidence as EvidenceItem[]);
      if (state?.artifacts) setArtifacts(state.artifacts as ArtifactItem[]);
      return null;
    },
  });

  // Track agent activity by polling for CopilotKit's Stop button.
  // This is the most reliable signal — it's visible for the entire
  // duration the agent is working, including tool execution gaps.
  useEffect(() => {
    const check = () => {
      const hasStop = !!document.querySelector(
        'button[class*="stop" i], button[class*="Stop"]'
      );
      setIsActive(hasStop);
    };
    const id = setInterval(check, 300);
    return () => clearInterval(id);
  }, []);

  return (
    <>
      <MermaidAutoRenderer />
      <div className="flex h-screen flex-col bg-gray-950">
        {/* Header */}
        <header className="relative flex items-center justify-between border-b border-gray-800/60 bg-gray-950 px-6 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600/10 text-blue-400">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                className="h-4.5 w-4.5"
              >
                <path
                  fillRule="evenodd"
                  d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.452 4.391l3.328 3.329a.75.75 0 1 1-1.06 1.06l-3.329-3.328A7 7 0 0 1 2 9Z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div>
              <h1 className="text-sm font-semibold text-gray-100">
                Codebase Agent
              </h1>
              <p className="text-[11px] text-gray-500">
                AI-powered investigation
              </p>
            </div>
          </div>
          <button
            onClick={() => setShowEvidence(!showEvidence)}
            className="rounded-lg border border-gray-700/60 bg-gray-900/50 px-3 py-1.5 text-xs text-gray-400 hover:bg-gray-800 hover:text-gray-200 transition-all lg:hidden"
          >
            {showEvidence ? "Hide Panel" : "Evidence"}
          </button>
          {/* Subtle bottom glow */}
          <div className="pointer-events-none absolute inset-x-0 -bottom-px h-px bg-gradient-to-r from-transparent via-blue-500/20 to-transparent" />
        </header>

        {/* Main content */}
        <div className="flex flex-1 overflow-hidden">
          {/* Chat area */}
          <div className="relative flex-1 min-w-0">
            <CopilotChat
              className="h-full copilotKitChat"
              labels={{
                title: "Codebase Investigation",
                initial:
                  "Ask me anything about the codebase. I'll investigate using search and file retrieval tools to find evidence-backed answers.",
                placeholder: "Ask a question about the codebase...",
              }}
              AssistantMessage={SmoothMessage}
            />
            {/* Thinking bar — visible during tool execution gaps */}
            {isActive && (
              <div className="pointer-events-none absolute bottom-16 left-0 right-0 flex justify-center animate-fadeIn">
                <div className="pointer-events-auto flex items-center gap-2 rounded-full border border-blue-900/40 bg-gray-950/90 px-4 py-2 shadow-lg backdrop-blur-sm">
                  <div className="flex gap-1">
                    <span className="h-1.5 w-1.5 rounded-full bg-blue-400 thinking-dot-1" />
                    <span className="h-1.5 w-1.5 rounded-full bg-blue-400 thinking-dot-2" />
                    <span className="h-1.5 w-1.5 rounded-full bg-blue-400 thinking-dot-3" />
                  </div>
                  <span className="text-xs text-gray-400">
                    Investigating codebase...
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Evidence sidebar */}
          <div
            className={`w-80 flex-shrink-0 border-l border-gray-800/60 bg-[rgb(6,10,23)] ${showEvidence ? "block" : "hidden"} lg:block`}
          >
            <EvidencePanel
              plan={plan}
              evidence={evidence}
              artifacts={artifacts}
              isActive={isActive}
            />
          </div>
        </div>
      </div>
    </>
  );
}
