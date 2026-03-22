import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool

from app.agent.graph import build_graph


@tool
def mock_search(query: str) -> str:
    """Mock search tool for testing."""
    return (
        f"Found results for: {query}\n"
        "- auth/login.py: handles user authentication\n"
        "- auth/middleware.py: JWT token validation"
    )


@tool
def mock_get_file(file_path: str) -> str:
    """Mock file retrieval for testing."""
    return (
        f"# Content of {file_path}\n"
        "def authenticate(user, password):\n"
        "    return check_credentials(user, password)"
    )


class FakeModel:
    """Fake LLM that returns predetermined responses based on call count."""

    def __init__(self):
        self._call_count = 0

    def bind_tools(self, tools):
        bound = FakeModelWithTools(tools)
        bound._call_count = self._call_count
        return bound

    async def ainvoke(self, messages, **kwargs):
        self._call_count += 1
        if self._call_count == 1:
            return AIMessage(
                content="Plan: 1. Search for auth-related files 2. Read the main auth module"
            )
        if self._call_count == 3:
            return AIMessage(content="ANSWER")
        return AIMessage(
            content="Authentication is handled in `auth/login.py` which contains "
            "the `authenticate()` function. JWT validation is done in `auth/middleware.py`."
        )


class FakeModelWithTools:
    """Fake LLM that returns tool calls."""

    def __init__(self, tools):
        self._tools = tools
        self._call_count = 0

    async def ainvoke(self, messages, **kwargs):
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "id": "call_1",
                    "name": "mock_search",
                    "args": {"query": "authentication"},
                }
            ],
        )


@pytest.mark.asyncio
async def test_agent_graph_full_flow():
    """Test the agent graph flows through plan -> investigate -> decide -> answer."""
    fake_model = FakeModel()
    graph = build_graph(model=fake_model, tools=[mock_search, mock_get_file])

    result = await graph.ainvoke(
        {
            "question": "Where is authentication handled?",
            "messages": [HumanMessage(content="Where is authentication handled?")],
            "plan": "",
            "evidence": [],
            "iteration": 0,
            "decision": "",
            "answer": "",
        }
    )

    assert result["plan"] != ""
    assert "Plan:" in result["plan"]
    assert len(result["evidence"]) > 0
    assert result["evidence"][0]["tool"] == "mock_search"
    assert result["answer"] != ""
    assert "auth" in result["answer"].lower()
    assert result["iteration"] >= 1


@pytest.mark.asyncio
async def test_agent_graph_max_iterations():
    """Test that the agent stops after max iterations even if decide says CONTINUE."""

    class AlwaysContinueModel:
        def __init__(self):
            self._call_count = 0

        def bind_tools(self, tools):
            return AlwaysContinueModelWithTools()

        async def ainvoke(self, messages, **kwargs):
            self._call_count += 1
            if self._call_count == 1:
                return AIMessage(content="Plan: search everything")
            if "CONTINUE or ANSWER" in str(messages):
                return AIMessage(content="CONTINUE")
            return AIMessage(content="Based on limited evidence, here is what I found.")

    class AlwaysContinueModelWithTools:
        async def ainvoke(self, messages, **kwargs):
            return AIMessage(
                content="",
                tool_calls=[{"id": "call_x", "name": "mock_search", "args": {"query": "test"}}],
            )

    model = AlwaysContinueModel()
    graph = build_graph(model=model, tools=[mock_search])

    result = await graph.ainvoke(
        {
            "question": "Test question",
            "messages": [HumanMessage(content="Test question")],
            "plan": "",
            "evidence": [],
            "iteration": 0,
            "decision": "",
            "answer": "",
        }
    )

    assert result["iteration"] >= 3
    assert result["answer"] != ""
