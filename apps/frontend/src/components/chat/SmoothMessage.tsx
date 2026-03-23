"use client";

import { AnimatedMarkdown } from "flowtoken";
import "flowtoken/dist/styles.css";

function ThinkingDots() {
  return (
    <div className="flex items-center gap-2 py-3">
      <div className="flex gap-1">
        <span
          className="h-1.5 w-1.5 rounded-full bg-blue-400"
          style={{ animation: "thinkDot 1.2s ease-in-out infinite" }}
        />
        <span
          className="h-1.5 w-1.5 rounded-full bg-blue-400"
          style={{ animation: "thinkDot 1.2s ease-in-out 0.2s infinite" }}
        />
        <span
          className="h-1.5 w-1.5 rounded-full bg-blue-400"
          style={{ animation: "thinkDot 1.2s ease-in-out 0.4s infinite" }}
        />
      </div>
      <span className="text-[13px] text-gray-500">Investigating...</span>
    </div>
  );
}

/**
 * Custom assistant message renderer that uses FlowToken's AnimatedMarkdown
 * for smooth token-by-token streaming animation, with a thinking indicator
 * when the agent is working but not yet streaming text.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export default function SmoothMessage(props: any) {
  const content = props?.message?.content || "";
  const isLoading = props?.isLoading;
  const isGenerating = props?.isGenerating;

  // No content yet but agent is working — show thinking indicator
  if (!content && (isLoading || isGenerating)) {
    return <ThinkingDots />;
  }

  if (!content) return null;

  return (
    <div className="prose prose-invert prose-sm max-w-none py-2">
      <AnimatedMarkdown
        content={content}
        animation="fadeIn"
        animationDuration="0.35s"
        animationTimingFunction="ease-out"
      />
      {/* Show thinking indicator below content while more is loading */}
      {isLoading && <ThinkingDots />}
    </div>
  );
}
