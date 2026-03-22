"use client";

import { CopilotChat } from "@copilotkit/react-ui";
import "./copilotkit-overrides.css";

export default function ChatPage() {
  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center border-b border-gray-800 px-6 py-4">
        <h1 className="text-lg font-semibold text-white">Codebase Agent</h1>
      </header>
      <div className="flex-1 overflow-hidden">
        <CopilotChat
          className="h-full copilotKitChat"
          labels={{
            title: "Codebase Investigation",
            initial: "Ask me anything about the codebase. I'll investigate using search and file retrieval tools to find evidence-backed answers.",
            placeholder: "Ask a question about the codebase...",
          }}
        />
      </div>
    </div>
  );
}
