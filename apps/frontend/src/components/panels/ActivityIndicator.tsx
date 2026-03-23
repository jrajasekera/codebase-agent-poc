"use client";

export default function ActivityIndicator() {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-blue-900/50 bg-blue-950/30 px-3 py-2">
      <span className="relative flex h-2.5 w-2.5">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-blue-400 opacity-75" />
        <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-blue-500" />
      </span>
      <span className="text-xs font-medium text-blue-300">Investigating...</span>
    </div>
  );
}
