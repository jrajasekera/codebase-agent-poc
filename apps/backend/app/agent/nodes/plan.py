from langchain_core.messages import SystemMessage

from app.agent.prompts import PLAN_SYSTEM_PROMPT
from app.agent.state import AgentState


def _extract_question(state: AgentState) -> str:
    """Extract the user's question from the latest human message."""
    for msg in reversed(state.get("messages", [])):
        if hasattr(msg, "type") and msg.type == "human":
            content = msg.content
            return content if isinstance(content, str) else str(content)
    return state.get("question", "")


def make_plan_node(model):
    """Create the plan node with the given model."""

    async def plan_node(state: AgentState) -> dict:
        question = _extract_question(state)
        response = await model.ainvoke(
            [
                SystemMessage(content=PLAN_SYSTEM_PROMPT),
                ("human", question),
            ]
        )
        print(f"[plan] question={question[:80]} plan_len={len(response.content)}", flush=True)
        return {
            "question": question,
            "plan": response.content,
            "messages": [response],
            "iteration": 0,
        }

    return plan_node
