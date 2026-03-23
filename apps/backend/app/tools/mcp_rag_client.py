import json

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
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"Search unavailable: {exc}"


@tool
def get_file(file_path: str) -> str:
    """Retrieve the content of a specific file from the codebase.

    Args:
        file_path: The path to the file to retrieve (e.g. 'services/auth/app.py').
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.get(
                f"{settings.rag_api_base_url}/api/files",
                params={"path": file_path},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"File retrieval unavailable: {exc}"


@tool
def get_symbol(name: str) -> str:
    """Look up a symbol (function, class, variable) by name and get its definition.

    Args:
        name: The symbol name to look up (e.g. 'create_order', 'User', 'get_db').
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/symbols",
                json={"name": name},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"Symbol lookup unavailable: {exc}"


@tool
def get_symbol_references(symbol_name: str) -> str:
    """Find all references to a symbol across the codebase.

    Args:
        symbol_name: The name of the symbol to find references for.
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/symbol-references",
                json={"symbol_name": symbol_name},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"References unavailable: {exc}"


def get_default_tools() -> list:
    """Return the default set of RAG tools."""
    return [semantic_search, get_file, get_symbol, get_symbol_references]
