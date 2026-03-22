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
