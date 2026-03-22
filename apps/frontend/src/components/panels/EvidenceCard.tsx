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
