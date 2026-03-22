from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import SecretStr

from app.agent.nodes.answer import make_answer_node
from app.agent.nodes.decide import make_decide_node, route_after_decide
from app.agent.nodes.investigate import make_investigate_node
from app.agent.nodes.plan import make_plan_node
from app.agent.state import AgentState
from app.config import settings
from app.tools.mcp_rag_client import get_default_tools


def build_graph(model=None, tools=None):
    """Build and compile the codebase investigation agent graph.

    Args:
        model: LangChain chat model. Defaults to ChatOpenAI from settings.
        tools: List of LangChain tools. Defaults to RAG tools.

    Returns:
        Compiled LangGraph StateGraph.
    """
    if model is None:
        model = ChatOpenAI(
            model=settings.openai_model,
            api_key=SecretStr(settings.openai_api_key),
        )
    if tools is None:
        tools = get_default_tools()

    builder = StateGraph(AgentState)

    builder.add_node("plan", make_plan_node(model))
    builder.add_node("investigate", make_investigate_node(model, tools))
    builder.add_node("decide", make_decide_node(model))
    builder.add_node("answer", make_answer_node(model))

    builder.add_edge(START, "plan")
    builder.add_edge("plan", "investigate")
    builder.add_edge("investigate", "decide")
    builder.add_conditional_edges("decide", route_after_decide)
    builder.add_edge("answer", END)

    return builder.compile()
