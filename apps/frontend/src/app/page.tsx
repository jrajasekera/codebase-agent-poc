export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl text-center">
        <h1 className="mb-2 text-4xl font-bold tracking-tight text-white">
          Codebase Agent
        </h1>
        <p className="mb-8 text-lg text-gray-400">
          Ask questions about your codebase and get grounded, evidence-backed answers.
        </p>
        <div className="relative">
          <input
            type="text"
            placeholder="Ask a question about the codebase..."
            disabled
            className="w-full rounded-xl border border-gray-700 bg-gray-900 px-5 py-4 text-gray-300 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
          />
          <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs text-gray-600">
            Coming soon
          </span>
        </div>
      </div>
    </main>
  );
}
