from langchain_core.messages import SystemMessage

from app.agent.prompts import DECIDE_SYSTEM_PROMPT
from app.agent.state import AgentState

MAX_ITERATIONS = 3


def make_decide_node(model):
    """Create the decide node with the given model."""

    async def decide_node(state: AgentState) -> dict:
        if state.get("iteration", 0) >= MAX_ITERATIONS:
            return {"decision": "ANSWER"}

        evidence_summary = "\n".join(
            f"- [{e['tool']}({e['args']})] → {e['result'][:200]}"
            for e in state.get("evidence", [])
        )

        response = await model.ainvoke(
            [
                SystemMessage(
                    content=(
                        f"{DECIDE_SYSTEM_PROMPT}\n\n"
                        f"## Question\n{state['question']}\n\n"
                        f"## Plan\n{state['plan']}\n\n"
                        f"## Evidence ({len(state.get('evidence', []))} items)\n"
                        f"{evidence_summary or 'None'}\n\n"
                        f"## Iterations: {state.get('iteration', 0)}/{MAX_ITERATIONS}"
                    )
                ),
            ]
        )

        first_word = (
            response.content.strip().split()[0].upper() if response.content.strip() else ""
        )
        decision = "ANSWER" if first_word == "ANSWER" else "CONTINUE"
        return {"decision": decision}

    return decide_node


def route_after_decide(state: AgentState) -> str:
    """Conditional edge: route to 'investigate' or 'answer'."""
    return "answer" if state.get("decision") == "ANSWER" else "investigate"
