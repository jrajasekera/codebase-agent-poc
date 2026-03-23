from langchain_core.messages import AIMessage, ToolMessage

from app.agent.state import AgentState


async def collect_evidence(state: AgentState) -> dict:
    """Extract evidence from the latest tool call/result messages."""
    messages = state.get("messages", [])
    new_evidence: list[dict] = []

    # Walk backwards: find ToolMessages and the AIMessage that triggered them
    tool_msgs: list[ToolMessage] = []
    ai_msg: AIMessage | None = None
    for msg in reversed(messages):
        if isinstance(msg, ToolMessage):
            tool_msgs.insert(0, msg)
        elif isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            ai_msg = msg
            break
        else:
            break

    if ai_msg and tool_msgs:
        tc_map = {tc["id"]: tc for tc in ai_msg.tool_calls}
        for tm in tool_msgs:
            tc = tc_map.get(tm.tool_call_id, {})
            new_evidence.append(
                {
                    "tool": tc.get("name", getattr(tm, "name", "tool")),
                    "args": tc.get("args", {}),
                    "result": (tm.content or "")[:2000],
                }
            )

    return {"evidence": new_evidence}
