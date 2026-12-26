"""Point d'entrée public pour exécuter l'agent Single Agent LangGraph."""
from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from pathlib import Path

from langchain_core.messages import HumanMessage

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "tools"))

from agent.graph import graph
from agent.state import AgentState

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)


def run_agent(question: str, thread_id: str | None = None) -> dict:
    """Exécute l'agent sur une question et retourne un dict structuré.

    Args:
        question: La question en langage naturel.
        thread_id: Identifiant de fil de conversation (mémoire persistante).
                   Si None, un UUID est généré (session isolée).

    Returns:
        {
            "answer": str,
            "sources": list[SourceEntry],
            "trace": list[TraceEntry],
            "iterations": int,
            "reflection_count": int,
            "elapsed_s": float,
            "thread_id": str,
        }
    """
    if thread_id is None:
        thread_id = str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    initial_state: AgentState = {
        "messages": [HumanMessage(content=question)],
        "sources": [],
        "trace": [],
        "iterations": 0,
        "reflection_count": 0,
        "final_answer": "",
    }

    t0 = time.perf_counter()
    final_state = graph.invoke(initial_state, config=config)
    elapsed = round(time.perf_counter() - t0, 2)

    return {
        "answer": final_state.get("final_answer", ""),
        "sources": final_state.get("sources", []),
        "trace": final_state.get("trace", []),
        "iterations": final_state.get("iterations", 0),
        "reflection_count": final_state.get("reflection_count", 0),
        "elapsed_s": elapsed,
        "thread_id": thread_id,
    }


def run_agent_stream(question: str, thread_id: str | None = None):
    """Version streaming : génère les événements du graphe au fil de l'exécution.

    Yields:
        dict avec "node" et "data" pour chaque étape du graphe.
    """
    if thread_id is None:
        thread_id = str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    initial_state: AgentState = {
        "messages": [HumanMessage(content=question)],
        "sources": [],
        "trace": [],
        "iterations": 0,
        "reflection_count": 0,
        "final_answer": "",
    }

    for event in graph.stream(initial_state, config=config, stream_mode="updates"):
        for node_name, node_output in event.items():
            yield {"node": node_name, "data": node_output}


# ---------------------------------------------------------------------------
# CLI rapide pour tests manuels
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Quels sont les cinq niveaux de maintenance industrielle ?"
    print(f"\n{'='*60}")
    print(f"Question : {question}")
    print(f"{'='*60}\n")

    result = run_agent(question)

    print(f"Réponse ({result['iterations']} itérations, {result['elapsed_s']}s) :\n")
    print(result["answer"])

    if result["sources"]:
        print(f"\nSources ({len(result['sources'])}) :")
        for s in result["sources"]:
            print(f"  [{s['tool']}] {s['reference']}")

    print(f"\nTrace ({len(result['trace'])} étapes) :")
    for t in result["trace"]:
        tool_info = f" → {t['tool_name']}({t['tool_args']})" if t["tool_name"] else ""
        print(f"  [{t['timestamp']}] {t['node']}{tool_info}")
        if t["observation"]:
            print(f"    obs: {t['observation'][:100]}")
