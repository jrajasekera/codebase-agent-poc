"use client";

import type { ArtifactItem, EvidenceItem } from "@/lib/types";
import ArtifactCard from "@/components/artifacts/ArtifactCard";
import ActivityIndicator from "./ActivityIndicator";
import EvidenceCard from "./EvidenceCard";

interface EvidencePanelProps {
  plan: string;
  evidence: EvidenceItem[];
  artifacts: ArtifactItem[];
  isActive: boolean;
}

export default function EvidencePanel({
  plan,
  evidence,
  artifacts,
  isActive,
}: EvidencePanelProps) {
  const hasContent = plan || evidence.length > 0 || artifacts.length > 0;

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="border-b border-gray-800/60 px-4 py-3.5">
        <div className="flex items-center gap-2">
          <div className="h-1.5 w-1.5 rounded-full bg-gray-600" />
          <h2 className="text-[11px] font-semibold uppercase tracking-widest text-gray-500">
            Investigation
          </h2>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Activity indicator */}
        {isActive && <ActivityIndicator />}

        {/* Plan */}
        {plan && (
          <div className="animate-fadeIn rounded-xl border border-gray-800/60 bg-gray-900/30 p-3.5">
            <h3 className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-widest text-gray-500">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 16 16"
                fill="currentColor"
                className="h-3 w-3"
              >
                <path d="M11.046 2.5a.75.75 0 0 1 .75.75v.688l.822-.537a.75.75 0 0 1 .824 1.252l-.95.622.95.622a.75.75 0 0 1-.824 1.252l-.822-.537v.688a.75.75 0 0 1-1.5 0V5.942l-.822.537a.75.75 0 1 1-.824-1.252l.95-.622-.95-.622a.75.75 0 1 1 .824-1.252l.822.537V3.25a.75.75 0 0 1 .75-.75Z" />
                <path d="M3.5 9.75a.75.75 0 0 0-1.5 0v.57l-.412-.27a.75.75 0 1 0-.824 1.252l.538.352-.538.352a.75.75 0 0 0 .824 1.252l.412-.27v.57a.75.75 0 0 0 1.5 0v-.57l.412.27a.75.75 0 1 0 .824-1.252l-.538-.352.538-.352a.75.75 0 1 0-.824-1.252l-.412.27v-.57Z" />
                <path d="M8.75 8.5a.75.75 0 0 0-1.5 0v.57l-.412-.27a.75.75 0 0 0-.824 1.252l.538.352-.538.352a.75.75 0 1 0 .824 1.252l.412-.27v.57a.75.75 0 0 0 1.5 0v-.57l.412.27a.75.75 0 1 0 .824-1.252L9.7 10.404l.538-.352a.75.75 0 0 0-.824-1.252l-.412.27V8.5Z" />
              </svg>
              Plan
            </h3>
            <p className="text-[13px] leading-relaxed text-gray-300 whitespace-pre-wrap">
              {plan}
            </p>
          </div>
        )}

        {/* Artifacts */}
        {artifacts.length > 0 && (
          <div className="animate-fadeIn">
            <h3 className="mb-2.5 text-[11px] font-semibold uppercase tracking-widest text-gray-500">
              Diagrams ({artifacts.length})
            </h3>
            <div className="space-y-2.5">
              {artifacts.map((artifact, i) => (
                <ArtifactCard key={`artifact-${i}`} artifact={artifact} />
              ))}
            </div>
          </div>
        )}

        {/* Evidence */}
        {evidence.length > 0 && (
          <div>
            <h3 className="mb-2.5 text-[11px] font-semibold uppercase tracking-widest text-gray-500">
              Evidence ({evidence.length})
            </h3>
            <div className="space-y-2">
              {evidence.map((item, i) => (
                <div key={`${item.tool}-${i}`} className="animate-slideIn">
                  <EvidenceCard item={item} />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty state */}
        {!hasContent && !isActive && (
          <div className="flex h-full flex-col items-center justify-center gap-3 px-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gray-800/50 text-gray-600">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                className="h-5 w-5"
              >
                <path
                  fillRule="evenodd"
                  d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.452 4.391l3.328 3.329a.75.75 0 1 1-1.06 1.06l-3.329-3.328A7 7 0 0 1 2 9Z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div className="text-center">
              <p className="text-[13px] font-medium text-gray-500">
                No investigation yet
              </p>
              <p className="mt-1 text-[12px] text-gray-600">
                Evidence, diagrams, and search results will appear here as the
                agent works.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
