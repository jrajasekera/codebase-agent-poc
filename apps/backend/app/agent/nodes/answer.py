from langchain_core.messages import SystemMessage

from app.agent.prompts import ANSWER_SYSTEM_PROMPT
from app.agent.state import AgentState


def make_answer_node(model):
    """Create the answer node with the given model."""

    async def answer_node(state: AgentState) -> dict:
        evidence_text = "\n\n".join(
            f"### {e['tool']}({e['args']})\n```\n{e['result'][:3000]}\n```"
            for e in state.get("evidence", [])
        )

        response = await model.ainvoke(
            [
                SystemMessage(
                    content=(
                        f"{ANSWER_SYSTEM_PROMPT}\n\n"
                        f"## Evidence Gathered\n{evidence_text or 'No evidence was gathered.'}"
                    )
                ),
                ("human", state["question"]),
            ]
        )

        return {
            "answer": response.content,
            "messages": [response],
        }

    return answer_node
