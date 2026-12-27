"""
Évaluation du RAG classique (baseline) sur le jeu de questions commun.
Mesure : réponse, sources, temps, tokens (via usage OpenAI), nb appels LLM.
"""
import json
import os
import sys
import time
from pathlib import Path

# --- Chemins ---
EVAL_DIR  = Path(__file__).resolve().parent
ROOT      = EVAL_DIR.parent
BASELINE  = Path.home() / "rag-mini"

# Charger l'env du projet agentic (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

# Ajouter le src du RAG classique au path
sys.path.insert(0, str(BASELINE / "src"))

from openai import OpenAI

# Importer les modules du RAG classique
from retrieval import retrieve
from generation import (
    SCORE_THRESHOLD, NO_ANSWER, build_prompt,
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL,
)


def _call_llm_with_usage(prompt: str) -> tuple[str, int, int]:
    """Appelle le LLM et retourne (réponse, tokens_input, tokens_output)."""
    client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    usage = response.usage
    tokens_in  = usage.prompt_tokens     if usage else 0
    tokens_out = usage.completion_tokens if usage else 0
    return response.choices[0].message.content.strip(), tokens_in, tokens_out


def run_baseline(question: str) -> dict:
    """Exécute le pipeline RAG classique sur une question."""
    t0 = time.perf_counter()
    llm_calls = 0
    tokens_in_total = tokens_out_total = 0

    chunks = retrieve(question, k=5)
    kept   = [c for c in chunks if c["score"] >= SCORE_THRESHOLD]

    if not kept:
        answer  = NO_ANSWER
        sources = []
    else:
        prompt = build_prompt(question, kept)
        answer, ti, to = _call_llm_with_usage(prompt)
        llm_calls = 1
        tokens_in_total  = ti
        tokens_out_total = to
        if NO_ANSWER in answer:
            answer  = NO_ANSWER
            sources = []
        else:
            import re
            cited = set()
            for group in re.findall(r"\[([\d,\s]+)\]", answer):
                cited.update(int(n) for n in re.findall(r"\d+", group))
            used    = [c for i, c in enumerate(kept, 1) if i in cited] or kept
            sources = sorted({(c["source"], c["page"]) for c in used})

    elapsed = round(time.perf_counter() - t0, 2)
    return {
        "answer":        answer,
        "sources":       sources,
        "elapsed_s":     elapsed,
        "llm_calls":     llm_calls,
        "tokens_in":     tokens_in_total,
        "tokens_out":    tokens_out_total,
        "chunks_retrieved": len(chunks),
        "chunks_kept":   len(kept),
    }


if __name__ == "__main__":
    questions_file = EVAL_DIR / "questions.json"
    questions = json.loads(questions_file.read_text(encoding="utf-8"))

    results = []
    for q in questions:
        print(f"\n[{q['id']}] {q['question'][:70]}")
        try:
            r = run_baseline(q["question"])
        except Exception as exc:
            r = {"answer": f"ERREUR: {exc}", "sources": [], "elapsed_s": 0,
                 "llm_calls": 0, "tokens_in": 0, "tokens_out": 0,
                 "chunks_retrieved": 0, "chunks_kept": 0}
        entry = {**q, **r, "answer": r["answer"][:500]}
        results.append(entry)
        print(f"  → {r['elapsed_s']}s | llm={r['llm_calls']} | "
              f"tok_in={r['tokens_in']} tok_out={r['tokens_out']}")
        print(f"  → {r['answer'][:120]}")

    out = EVAL_DIR / "baseline_results.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRésultats sauvegardés → {out}")
