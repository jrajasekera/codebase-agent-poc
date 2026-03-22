/** Matches the evidence dict shape from the backend AgentState */
export interface EvidenceItem {
  tool: string;
  args: Record<string, unknown>;
  result: string;
}
