"""Mock RAG API that serves codebase search and retrieval over mock data."""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from data import FILES, REFERENCES, SYMBOLS

app = FastAPI(title="Mock RAG API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str
    limit: int = 5


class SearchResult(BaseModel):
    file: str
    snippet: str
    score: float


class SymbolRequest(BaseModel):
    name: str


class ReferencesRequest(BaseModel):
    symbol_name: str


def _search_files(query: str, limit: int) -> list[dict]:
    """Simple keyword search across file contents and paths."""
    query_lower = query.lower()
    keywords = query_lower.split()
    results = []

    for path, content in FILES.items():
        text = f"{path} {content}".lower()
        # Score = number of keyword matches
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            # Extract a relevant snippet (first matching line)
            lines = content.split("\n")
            snippet_lines = [
                line.strip()
                for line in lines
                if any(kw in line.lower() for kw in keywords)
            ]
            snippet = "\n".join(snippet_lines[:5]) if snippet_lines else lines[0]
            results.append(
                {"file": path, "snippet": snippet, "score": score / len(keywords)}
            )

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/search")
def semantic_search(body: SearchRequest):
    results = _search_files(body.query, body.limit)
    return {"query": body.query, "results": results, "total": len(results)}


@app.get("/api/files")
def get_file(path: str = Query(...)):
    content = FILES.get(path)
    if content is None:
        raise HTTPException(status_code=404, detail=f"File not found: {path}")
    return {"path": path, "content": content, "language": "python"}


@app.post("/api/symbols")
def get_symbol(body: SymbolRequest):
    sym = SYMBOLS.get(body.name)
    if sym is None:
        raise HTTPException(status_code=404, detail=f"Symbol not found: {body.name}")
    return {
        "name": body.name,
        **sym,
        "source": _get_symbol_source(sym),
    }


@app.post("/api/symbol-references")
def get_symbol_references(body: ReferencesRequest):
    refs = REFERENCES.get(body.symbol_name, [])
    return {
        "symbol": body.symbol_name,
        "references": refs,
        "total": len(refs),
    }


def _get_symbol_source(sym: dict) -> str:
    """Extract the source code for a symbol from its file."""
    content = FILES.get(sym["file"], "")
    lines = content.split("\n")
    start = max(0, sym["line"] - 1)
    # Grab lines until next top-level definition or end of file
    end = start + 1
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if (
            line
            and not line[0].isspace()
            and (
                line.startswith("def ")
                or line.startswith("class ")
                or line.startswith("@")
            )
        ):
            break
        end = i + 1
    return "\n".join(lines[start:end])
