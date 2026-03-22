from langchain_core.messages import AIMessage, SystemMessage, ToolMessage

from app.agent.prompts import INVESTIGATE_SYSTEM_PROMPT
from app.agent.state import AgentState


def make_investigate_node(model, tools):
    """Create the investigate node with the given model and tools."""
    tool_map = {t.name: t for t in tools}
    model_with_tools = model.bind_tools(tools)

    async def investigate_node(state: AgentState) -> dict:
        # Build context for the LLM
        system = SystemMessage(
            content=(
                f"{INVESTIGATE_SYSTEM_PROMPT}\n\n"
                f"## Investigation Plan\n{state['plan']}\n\n"
                f"## Evidence So Far\n"
                + (
                    "\n".join(
                        f"- [{e['tool']}] {e.get('summary', e.get('result', '')[:200])}"
                        for e in state.get("evidence", [])
                    )
                    or "None yet."
                )
            )
        )

        response = await model_with_tools.ainvoke([system] + state["messages"][-10:])

        new_messages: list = [response]
        new_evidence: list[dict] = []

        # Execute any tool calls
        if isinstance(response, AIMessage) and response.tool_calls:
            for tc in response.tool_calls:
                tool_fn = tool_map.get(tc["name"])
                if tool_fn is None:
                    result = f"Unknown tool: {tc['name']}"
                else:
                    result = await tool_fn.ainvoke(tc["args"])
                new_messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
                new_evidence.append(
                    {
                        "tool": tc["name"],
                        "args": tc["args"],
                        "result": str(result)[:2000],
                    }
                )

        return {
            "messages": new_messages,
            "evidence": new_evidence,
            "iteration": state.get("iteration", 0) + 1,
        }

    return investigate_node
