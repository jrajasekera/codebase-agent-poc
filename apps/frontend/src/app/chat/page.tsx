"use client";

import { useEffect, useRef, useState } from "react";
import { useCoAgentStateRender } from "@copilotkit/react-core";
import { CopilotChat } from "@copilotkit/react-ui";
import EvidencePanel from "@/components/panels/EvidencePanel";
import MermaidAutoRenderer from "@/components/chat/MermaidAutoRenderer";
import type { ArtifactItem, EvidenceItem } from "@/lib/types";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  const [showEvidence, setShowEvidence] = useState(false);
  const [plan, setPlan] = useState("");
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [artifacts, setArtifacts] = useState<ArtifactItem[]>([]);
  const [isActive, setIsActive] = useState(false);
  const idleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useCoAgentStateRender({
    name: "codebase_agent",
    render: ({ state }) => {
      if (state?.plan) setPlan(state.plan as string);
      if (state?.evidence) setEvidence(state.evidence as EvidenceItem[]);
      if (state?.artifacts) setArtifacts(state.artifacts as ArtifactItem[]);

      // Agent is active when we receive state updates
      setIsActive(true);
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
      idleTimerRef.current = setTimeout(() => setIsActive(false), 3000);

      return null;
    },
  });

  useEffect(() => {
    return () => {
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
    };
  }, []);

  return (
    <>
      <MermaidAutoRenderer />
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
            className={`w-80 flex-shrink-0 border-l border-gray-800 ${showEvidence ? "block" : "hidden"} lg:block`}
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
