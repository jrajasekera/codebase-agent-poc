"use client";

import { CopilotKit } from "@copilotkit/react-core";

export default function CopilotProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <CopilotKit runtimeUrl="/api/copilotkit" agent="codebase_agent" showDevConsole={false}>
      {children}
    </CopilotKit>
  );
}
