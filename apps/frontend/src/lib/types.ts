/** Matches the evidence dict shape from the backend AgentState */
export interface EvidenceItem {
  tool: string;
  args: Record<string, unknown>;
  result: string;
}

/** Matches the artifact dict shape from the backend AgentState */
export interface ArtifactItem {
  type: string;
  title: string;
  diagram_type: string;
  mermaid_source: string;
}
