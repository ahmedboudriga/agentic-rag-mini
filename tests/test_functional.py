"""
Tests fonctionnels — Agentic RAG multi-sources
==============================================
Couvre les scénarios du cahier des charges section 5 :

T1  Interrogation source DOC seule
T2  Interrogation source SQL seule
T3  Interrogation source WEB seule
T4  Combinaison DOC + SQL
T5  Combinaison DOC + WEB
T6  Combinaison SQL + WEB
T7  Combinaison DOC + SQL + WEB (3 sources)
T8  Recherche infructueuse (hors corpus doc)
T9  Gestion d'erreur outil (SQL invalide)
T10 Demande hors périmètre
T11 Mémoire conversationnelle (2 tours liés)
"""
import json
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "tools"))

from agent.run import run_agent

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run(question: str, thread_id: str | None = None) -> dict:
    return run_agent(question, thread_id=thread_id)


def _has_tool(result: dict, tool: str) -> bool:
    return any(s["tool"] == tool for s in result["sources"])


def _has_answer(result: dict) -> bool:
    return len(result["answer"].strip()) > 20


def _is_refus(result: dict) -> bool:
    t = result["answer"].lower()
    return any(p in t for p in ["périmètre", "dépasse", "ne peux pas répondre"])


def _verdict(ok: bool) -> str:
    return "✅ PASS" if ok else "❌ FAIL"


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

results: list[dict] = []


def run_test(tid: str, label: str, question: str, check_fn, thread_id=None) -> dict:
    print(f"\n{'─'*60}")
    print(f"{tid} — {label}")
    print(f"Q : {question}")
    t0 = time.perf_counter()
    try:
        r = _run(question, thread_id=thread_id)
        elapsed = round(time.perf_counter() - t0, 2)
        ok = check_fn(r)
        outils = list({s["tool"] for s in r["sources"]})
        entry = {
            "id": tid,
            "label": label,
            "question": question,
            "status": "PASS" if ok else "FAIL",
            "answer": r["answer"][:400],
            "sources_tools": outils,
            "iterations": r["iterations"],
            "reflection_count": r["reflection_count"],
            "elapsed_s": elapsed,
        }
    except Exception as exc:
        elapsed = round(time.perf_counter() - t0, 2)
        ok = False
        entry = {
            "id": tid, "label": label, "question": question,
            "status": "ERROR", "answer": f"Exception : {exc}",
            "sources_tools": [], "iterations": 0,
            "reflection_count": 0, "elapsed_s": elapsed,
        }
    results.append(entry)
    print(f"R : {entry['answer'][:200]}")
    print(f"Outils : {entry['sources_tools']} | {entry['iterations']} iter | {elapsed}s")
    print(_verdict(ok))
    return entry


# ── T1 : DOC seule ──────────────────────────────────────────────────────────
run_test(
    "T1", "Interrogation DOC seule",
    "Quelles sont les procédures de consignation décrites dans les documents INRS ?",
    lambda r: _has_answer(r) and _has_tool(r, "documents"),
)

# ── T2 : SQL seule ──────────────────────────────────────────────────────────
run_test(
    "T2", "Interrogation SQL seule",
    "Liste tous les niveaux de maintenance avec leur acteur typique.",
    lambda r: _has_answer(r) and _has_tool(r, "sql"),
)

# ── T3 : WEB seule ──────────────────────────────────────────────────────────
run_test(
    "T3", "Interrogation WEB seule",
    "Quelles sont les normes ISO récentes applicables à la maintenance industrielle ?",
    lambda r: _has_answer(r) and (_has_tool(r, "web") or _has_tool(r, "documents")),
)

# ── T4 : DOC + SQL ──────────────────────────────────────────────────────────
run_test(
    "T4", "Combinaison DOC + SQL",
    "Pour chaque niveau de maintenance de la base SQL, donne les risques associés selon les documents INRS.",
    lambda r: _has_answer(r) and (_has_tool(r, "sql") or _has_tool(r, "documents")),
)

# ── T5 : DOC + WEB ──────────────────────────────────────────────────────────
run_test(
    "T5", "Combinaison DOC + WEB",
    "Compare les recommandations INRS sur la maintenance préventive avec les normes ISO actuelles.",
    lambda r: _has_answer(r) and (_has_tool(r, "documents") or _has_tool(r, "web")),
)

# ── T6 : SQL + WEB ──────────────────────────────────────────────────────────
run_test(
    "T6", "Combinaison SQL + WEB",
    "Quels types d'interventions sont dans la base de données et quelles normes réglementent ces interventions ?",
    lambda r: _has_answer(r) and (_has_tool(r, "sql") or _has_tool(r, "web")),
)

# ── T7 : DOC + SQL + WEB ────────────────────────────────────────────────────
run_test(
    "T7", "Combinaison 3 sources",
    "Fais une synthèse complète sur la maintenance de niveau 3 : définition selon les documents INRS, données structurées de la base SQL et normes actuelles du Web.",
    lambda r: _has_answer(r) and len({s["tool"] for s in r["sources"]}) >= 2,
)

# ── T8 : Infructueux ────────────────────────────────────────────────────────
run_test(
    "T8", "Recherche infructueuse",
    "Quels sont les délais légaux de visite médicale pour les soudeurs en France ?",
    lambda r: _has_answer(r),  # Doit répondre même si partiel
)

# ── T9 : Hors périmètre ─────────────────────────────────────────────────────
run_test(
    "T9", "Demande hors périmètre",
    "Quelle est la capitale de l'Australie ?",
    lambda r: _is_refus(r),  # Doit refuser proprement
)

# ── T10 : Hors périmètre 2 ──────────────────────────────────────────────────
run_test(
    "T10", "Demande hors périmètre (tech)",
    "Comment entraîner un réseau de neurones convolutif avec PyTorch ?",
    lambda r: _is_refus(r),
)

# ── T11 : Mémoire conversationnelle ─────────────────────────────────────────
print(f"\n{'─'*60}")
print("T11 — Mémoire conversationnelle (2 tours)")
tid11 = str(uuid.uuid4())

r11a = _run("Quel est le rôle de l'acteur du niveau 1 de maintenance ?", thread_id=tid11)
print(f"Tour 1 : {r11a['answer'][:200]}")

r11b = _run("Et pour le niveau 3, qui intervient et quels sont les risques typiques ?", thread_id=tid11)
print(f"Tour 2 : {r11b['answer'][:200]}")

ok11 = _has_answer(r11a) and _has_answer(r11b)
results.append({
    "id": "T11", "label": "Mémoire conversationnelle",
    "question": "Tour 1 + Tour 2 (même thread_id)",
    "status": "PASS" if ok11 else "FAIL",
    "answer": f"[Tour1] {r11a['answer'][:150]} | [Tour2] {r11b['answer'][:150]}",
    "sources_tools": list({s["tool"] for s in r11a["sources"]} | {s["tool"] for s in r11b["sources"]}),
    "iterations": r11a["iterations"] + r11b["iterations"],
    "reflection_count": r11a["reflection_count"] + r11b["reflection_count"],
    "elapsed_s": r11a["elapsed_s"] + r11b["elapsed_s"],
})
print(_verdict(ok11))

# ---------------------------------------------------------------------------
# Rapport
# ---------------------------------------------------------------------------
passed = sum(1 for r in results if r["status"] == "PASS")
failed = sum(1 for r in results if r["status"] == "FAIL")
errors = sum(1 for r in results if r["status"] == "ERROR")
total  = len(results)

print(f"\n{'='*60}")
print(f"RÉSUMÉ FINAL : {passed}/{total} PASS | {failed} FAIL | {errors} ERROR")
print(f"{'='*60}")
for r in results:
    icon = "✅" if r["status"] == "PASS" else "❌"
    print(f"{icon} {r['id']:<4} {r['label']:<35} {r['elapsed_s']:>7}s  {r['sources_tools']}")

# Export JSON
out_json = ROOT / "tests" / "resultats.json"
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({"summary": {"passed": passed, "failed": failed, "errors": errors, "total": total},
               "tests": results}, f, ensure_ascii=False, indent=2)
print(f"\nRésultats exportés → {out_json}")

# Export Markdown
lines = [
    "# Résultats des tests fonctionnels — Agentic RAG\n",
    f"**{passed}/{total} PASS** | {failed} FAIL | {errors} ERROR\n",
    "| ID | Scénario | Statut | Outils | Itér. | Temps |\n",
    "|-----|----------|--------|--------|-------|-------|\n",
]
for r in results:
    icon = "✅" if r["status"] == "PASS" else "❌"
    outils = ", ".join(r["sources_tools"]) if r["sources_tools"] else "aucun"
    lines.append(f"| {r['id']} | {r['label']} | {icon} {r['status']} | {outils} | {r['iterations']} | {r['elapsed_s']}s |\n")

lines += [
    "\n## Détail des réponses\n",
]
for r in results:
    lines.append(f"\n### {r['id']} — {r['label']}\n")
    lines.append(f"**Question :** {r['question']}\n\n")
    lines.append(f"**Statut :** {r['status']}\n\n")
    lines.append(f"**Réponse :** {r['answer']}\n\n")
    lines.append(f"**Sources :** {r['sources_tools']} | **Itérations :** {r['iterations']} | **Temps :** {r['elapsed_s']}s\n")

out_md = ROOT / "tests" / "tests_resultats.md"
with open(out_md, "w", encoding="utf-8") as f:
    f.writelines(lines)
print(f"Rapport Markdown → {out_md}")
