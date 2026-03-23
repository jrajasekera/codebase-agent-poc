import re

from langchain_core.messages import SystemMessage

from app.agent.prompts import ANSWER_SYSTEM_PROMPT
from app.agent.state import AgentState

_MERMAID_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)

_DIAGRAM_TYPES = {
    "sequencediagram": "sequence",
    "classdiagram": "class",
    "graph": "flowchart",
    "flowchart": "flowchart",
    "erdiagram": "er",
    "gantt": "gantt",
    "statediagram": "state",
}


def _detect_diagram_type(source: str) -> str:
    first_line = source.strip().split("\n")[0].strip().lower()
    for prefix, dtype in _DIAGRAM_TYPES.items():
        if first_line.startswith(prefix):
            return dtype
    return "flowchart"


def _extract_mermaid_artifacts(text: str) -> list[dict]:
    artifacts = []
    for i, match in enumerate(_MERMAID_RE.finditer(text)):
        source = match.group(1).strip()
        artifacts.append(
            {
                "type": "mermaid",
                "title": f"Diagram {i + 1}",
                "diagram_type": _detect_diagram_type(source),
                "mermaid_source": source,
            }
        )
    return artifacts


def make_answer_node(model):
    """Create the answer node with the given model."""

    async def answer_node(state: AgentState) -> dict:
        n_ev = len(state.get("evidence", []))
        n_art = len(state.get("artifacts", []))
        print(f"[answer] evidence={n_ev} artifacts={n_art}", flush=True)
        evidence_text = "\n\n".join(
            f"### {e['tool']}({e['args']})\n```\n{e['result'][:3000]}\n```"
            for e in state.get("evidence", [])
        )

        response = await model.ainvoke(
            [
                SystemMessage(
                    content=(
                        f"{ANSWER_SYSTEM_PROMPT}\n\n"
                        f"## Evidence Gathered\n{evidence_text or 'No evidence was gathered.'}"
                    )
                ),
                ("human", state.get("question", "")),
            ]
        )

        artifacts = _extract_mermaid_artifacts(response.content)

        # Strip mermaid blocks from the answer text so the chat shows clean text
        # (diagrams are rendered in the evidence panel instead)
        clean_answer = _MERMAID_RE.sub("", response.content).strip()

        return {
            "answer": clean_answer,
            "artifacts": artifacts,
            "messages": [response],
        }

    return answer_node
