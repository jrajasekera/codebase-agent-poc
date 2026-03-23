"use client";

import { AnimatedMarkdown } from "flowtoken";
import "flowtoken/dist/styles.css";

/**
 * Custom assistant message renderer that uses FlowToken's AnimatedMarkdown
 * for smooth token-by-token streaming animation.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export default function SmoothMessage(props: any) {
  const content = props?.message?.content || "";

  if (!content) return null;

  return (
    <div className="prose prose-invert prose-sm max-w-none py-2">
      <AnimatedMarkdown
        content={content}
        animation="fadeIn"
        animationDuration="0.35s"
        animationTimingFunction="ease-out"
      />
    </div>
  );
}
