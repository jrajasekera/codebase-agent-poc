from app.agent.state import AgentState

MAX_ITERATIONS = 3


def make_decide_node():
    """Create the decide node. Uses heuristic rules instead of an LLM call
    to avoid leaking 'CONTINUE'/'ANSWER' text into the CopilotKit chat stream."""

    async def decide_node(state: AgentState) -> dict:
        iteration = state.get("iteration", 0)
        evidence = state.get("evidence", [])

        print(f"[decide] iteration={iteration} evidence={len(evidence)}", flush=True)

        # Stop if max iterations reached
        if iteration >= MAX_ITERATIONS:
            return {"decision": "ANSWER"}

        # Stop if we've gathered enough evidence (at least 2 items)
        if len(evidence) >= 2:
            return {"decision": "ANSWER"}

        # Continue if we have no evidence yet
        if len(evidence) == 0:
            return {"decision": "CONTINUE"}

        # We have some evidence but less than 2 — do one more round
        if iteration < 2:
            return {"decision": "CONTINUE"}

        return {"decision": "ANSWER"}

    return decide_node


def route_after_decide(state: AgentState) -> str:
    """Conditional edge: route to 'investigate' or 'answer'."""
    return "answer" if state.get("decision") == "ANSWER" else "investigate"
