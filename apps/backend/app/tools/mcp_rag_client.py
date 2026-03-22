import httpx
from langchain_core.tools import tool

from app.config import settings

_TIMEOUT = 30.0


@tool
def semantic_search(query: str) -> str:
    """Search the codebase semantically for relevant code, files, and documentation.

    Args:
        query: Natural language search query describing what you're looking for.
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/search",
                json={"query": query, "limit": 5},
            )
            resp.raise_for_status()
            return resp.text
    except httpx.HTTPError as exc:
        return f"Search unavailable: {exc}"


@tool
def get_file(file_path: str) -> str:
    """Retrieve the content of a specific file from the codebase.

    Args:
        file_path: The path to the file to retrieve (e.g. 'src/auth/login.py').
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.get(
                f"{settings.rag_api_base_url}/api/files",
                params={"path": file_path},
            )
            resp.raise_for_status()
            return resp.text
    except httpx.HTTPError as exc:
        return f"File retrieval unavailable: {exc}"


def get_default_tools() -> list:
    """Return the default set of RAG tools."""
    return [semantic_search, get_file]
