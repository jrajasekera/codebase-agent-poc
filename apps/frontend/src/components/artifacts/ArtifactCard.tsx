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
