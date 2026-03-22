from langchain_core.messages import SystemMessage

from app.agent.prompts import PLAN_SYSTEM_PROMPT
from app.agent.state import AgentState


def make_plan_node(model):
    """Create the plan node with the given model."""

    async def plan_node(state: AgentState) -> dict:
        response = await model.ainvoke(
            [
                SystemMessage(content=PLAN_SYSTEM_PROMPT),
                ("human", state["question"]),
            ]
        )
        return {
            "plan": response.content,
            "messages": [response],
            "iteration": 0,
        }

    return plan_node
