from langchain_core.messages import AIMessage, SystemMessage

from app.agent.prompts import INVESTIGATE_SYSTEM_PROMPT
from app.agent.state import AgentState


def make_investigate_node(model, tools):
    """Create the investigate node. Only calls the LLM — tool execution is
    handled by a separate ToolNode in the graph."""
    model_with_tools = model.bind_tools(tools)

    async def investigate_node(state: AgentState) -> dict:
        system = SystemMessage(
            content=(
                f"{INVESTIGATE_SYSTEM_PROMPT}\n\n"
                f"## Investigation Plan\n{state.get('plan', '')}\n\n"
                f"## Evidence So Far\n"
                + (
                    "\n".join(
                        f"- [{e['tool']}] {e.get('result', '')[:200]}"
                        for e in state.get("evidence", [])
                    )
                    or "None yet."
                )
            )
        )

        response = await model_with_tools.ainvoke([system] + state["messages"][-10:])

        tool_calls = getattr(response, "tool_calls", None)
        n_tc = len(tool_calls) if tool_calls else 0
        it = state.get("iteration", 0)
        print(f"[investigate] iteration={it} tool_calls={n_tc}", flush=True)

        return {
            "messages": [response],
            "iteration": state.get("iteration", 0) + 1,
        }

    return investigate_node


def has_tool_calls(state: AgentState) -> str:
    """Route based on whether the last message has tool calls."""
    last_msg = state["messages"][-1]
    has_calls = isinstance(last_msg, AIMessage) and getattr(last_msg, "tool_calls", None)
    route = "tools" if has_calls else "decide"
    print(f"[has_tool_calls] route={route} msg_type={type(last_msg).__name__}", flush=True)
    return route
