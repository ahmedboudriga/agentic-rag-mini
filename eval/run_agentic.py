"""
Évaluation de l'Agentic RAG sur le jeu de questions commun.
Mesure : réponse, sources, temps, itérations, outils utilisés.
Note : les tokens ne sont pas retournés par Ollama via LangChain
       → on estime via len(prompt)/4 (approximation standard).
"""
import json
import sys
import time
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
ROOT     = EVAL_DIR.parent

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "tools"))

from agent.run import run_agent


def _estimate_tokens(text: str) -> int:
    """Estimation grossière : ~4 caractères par token."""
    return max(1, len(text) // 4)


def run_agentic(question: str) -> dict:
    """Exécute l'agent sur une question et retourne les métriques."""
    t0 = time.perf_counter()
    r  = run_agent(question)
    elapsed = round(time.perf_counter() - t0, 2)

    tools_used  = list({s["tool"] for s in r["sources"]})
    tok_in_est  = _estimate_tokens(question) * r["iterations"]
    tok_out_est = _estimate_tokens(r["answer"])

    return {
        "answer":           r["answer"],
        "sources_tools":    tools_used,
        "elapsed_s":        elapsed,
        "iterations":       r["iterations"],
        "reflection_count": r["reflection_count"],
        "llm_calls":        r["iterations"] + r["reflection_count"],
        "tokens_in_est":    tok_in_est,
        "tokens_out_est":   tok_out_est,
    }


if __name__ == "__main__":
    questions_file = EVAL_DIR / "questions.json"
    questions = json.loads(questions_file.read_text(encoding="utf-8"))

    results = []
    for q in questions:
        print(f"\n[{q['id']}] {q['question'][:70]}")
        try:
            r = run_agentic(q["question"])
        except Exception as exc:
            r = {"answer": f"ERREUR: {exc}", "sources_tools": [], "elapsed_s": 0,
                 "iterations": 0, "reflection_count": 0, "llm_calls": 0,
                 "tokens_in_est": 0, "tokens_out_est": 0}
        entry = {**q, **r, "answer": r["answer"][:500]}
        results.append(entry)
        print(f"  → {r['elapsed_s']}s | iter={r['iterations']} | "
              f"outils={r['sources_tools']}")
        print(f"  → {r['answer'][:120]}")

    out = EVAL_DIR / "agentic_results.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRésultats sauvegardés → {out}")
