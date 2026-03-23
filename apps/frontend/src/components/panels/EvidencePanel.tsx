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
    <div className="flex h-full flex-col bg-gray-950">
      <div className="border-b border-gray-800 px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-500">
          Investigation
        </h2>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Activity indicator */}
        {isActive && <ActivityIndicator />}

        {/* Plan */}
        {plan && (
          <div className="animate-fadeIn rounded-lg border border-gray-800 bg-gray-900/50 p-3">
            <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-gray-500">
              Plan
            </h3>
            <p className="text-sm text-gray-300 whitespace-pre-wrap">{plan}</p>
          </div>
        )}

        {/* Artifacts */}
        {artifacts.length > 0 && (
          <div className="animate-fadeIn">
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

        {/* Evidence */}
        {evidence.length > 0 && (
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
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
