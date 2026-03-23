from app.config import settings


def get_tools() -> list:
    """Return the RAG tools for the configured provider.

    Set RAG_PROVIDER env var to select:
      - "mock"  → built-in mock-rag HTTP service (default)

    To add a new provider, create a module in this package with a
    get_tools() function that returns a list of LangChain @tool functions,
    then add a branch here.
    """
    provider = settings.rag_provider

    if provider == "mock":
        from app.tools.mock_rag import get_tools as _get

        return _get()

    raise ValueError(f"Unknown RAG_PROVIDER={provider!r}. Available providers: mock")
