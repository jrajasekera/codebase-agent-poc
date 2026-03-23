from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from pydantic import SecretStr

from app.agent.nodes.answer import make_answer_node
from app.agent.nodes.collect_evidence import collect_evidence
from app.agent.nodes.decide import make_decide_node, route_after_decide
from app.agent.nodes.investigate import has_tool_calls, make_investigate_node
from app.agent.nodes.plan import make_plan_node
from app.agent.state import AgentState
from app.config import settings
from app.tools.mcp_rag_client import get_default_tools


def _get_langfuse_handler():
    """Create a Langfuse callback handler if credentials are configured.

    The Langfuse SDK reads LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, and
    LANGFUSE_BASE_URL from environment variables automatically.
    """
    if not settings.langfuse_secret_key or not settings.langfuse_public_key:
        return None
    try:
        import os

        # Ensure env vars are set for the Langfuse SDK
        os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key)
        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key)
        os.environ.setdefault("LANGFUSE_BASE_URL", settings.langfuse_base_url)

        from langfuse.langchain import CallbackHandler

        return CallbackHandler()
    except Exception:
        return None


def build_graph(model=None, tools=None):
    """Build and compile the codebase investigation agent graph.

    Graph flow:
        START → plan → investigate → [has_tools? → tools → collect_evidence → decide]
                                      [no_tools  → decide]
        decide → [CONTINUE → investigate] or [ANSWER → answer → END]
    """
    if model is None:
        callbacks = []
        langfuse_handler = _get_langfuse_handler()
        if langfuse_handler:
            callbacks.append(langfuse_handler)
            print("[langfuse] Tracing enabled", flush=True)

        model = ChatOpenAI(
            model=settings.openai_model,
            api_key=SecretStr(settings.openai_api_key),
            base_url=settings.openai_base_url,
            callbacks=callbacks or None,
        )
    if tools is None:
        tools = get_default_tools()

    builder = StateGraph(AgentState)

    builder.add_node("plan", make_plan_node(model))
    builder.add_node("investigate", make_investigate_node(model, tools))
    builder.add_node("tools", ToolNode(tools=tools))
    builder.add_node("collect_evidence", collect_evidence)
    builder.add_node("decide", make_decide_node())
    builder.add_node("answer", make_answer_node(model))

    builder.add_edge(START, "plan")
    builder.add_edge("plan", "investigate")
    builder.add_conditional_edges("investigate", has_tool_calls)
    builder.add_edge("tools", "collect_evidence")
    builder.add_edge("collect_evidence", "decide")
    builder.add_conditional_edges("decide", route_after_decide)
    builder.add_edge("answer", END)

    return builder.compile(checkpointer=MemorySaver())
