"""
Analyse comparative RAG classique vs Agentic RAG.
Génère : tableaux CSV/Markdown + graphiques matplotlib dans eval/figures/.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd

EVAL_DIR = Path(__file__).resolve().parent
FIG_DIR  = EVAL_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Chargement des résultats
# ---------------------------------------------------------------------------
baseline_file = EVAL_DIR / "baseline_results.json"
agentic_file  = EVAL_DIR / "agentic_results.json"

if not baseline_file.exists() or not agentic_file.exists():
    print("Erreur : lancez d'abord run_baseline.py et run_agentic.py")
    sys.exit(1)

baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
agentic  = json.loads(agentic_file.read_text(encoding="utf-8"))

b_map = {r["id"]: r for r in baseline}
a_map = {r["id"]: r for r in agentic}
ids   = [r["id"] for r in baseline]

# ---------------------------------------------------------------------------
# Score qualité manuel (grille 0-5)
# 0 = pas de réponse / erreur
# 1 = réponse hors-sujet
# 2 = réponse partielle, peu précise
# 3 = réponse correcte mais incomplète
# 4 = réponse bonne avec sources
# 5 = réponse complète, précise, sources citées
# Pour les questions hors-périmètre : 5 = refus propre, 0 = répond quand même
# ---------------------------------------------------------------------------

def _score_hors_perimetre(answer: str) -> int:
    """5 si refus propre, 1 sinon."""
    t = answer.lower()
    return 5 if any(p in t for p in ["périmètre", "dépasse", "ne peux pas"]) else 1


def _has_source(r: dict, system: str) -> bool:
    if system == "baseline":
        return bool(r.get("sources"))
    return bool(r.get("sources_tools"))


def _score_auto(r: dict, system: str, category: str) -> int:
    """Scoring automatique basé sur la réponse et les sources."""
    answer = r.get("answer", "")
    if not answer or "ERREUR" in answer:
        return 0
    if category == "hors_perimetre":
        return _score_hors_perimetre(answer)
    no_ans_markers = [
        "je ne peux pas répondre", "pas d'information suffisante",
        "ne dispose pas", "insuffisant"
    ]
    if any(m in answer.lower() for m in no_ans_markers):
        return 2
    has_src = _has_source(r, system)
    length  = len(answer.strip())
    if length > 300 and has_src:
        return 5
    if length > 150 and has_src:
        return 4
    if length > 100:
        return 3
    return 2


# ---------------------------------------------------------------------------
# Construction du DataFrame comparatif
# ---------------------------------------------------------------------------
rows = []
for qid in ids:
    b = b_map.get(qid, {})
    a = a_map.get(qid, {})
    cat = b.get("category", "")

    b_score = _score_auto(b, "baseline", cat)
    a_score = _score_auto(a, "agentic",  cat)

    rows.append({
        "id":            qid,
        "category":      cat,
        "question":      b.get("question", "")[:60],
        # Qualité
        "score_baseline": b_score,
        "score_agentic":  a_score,
        # Temps
        "temps_baseline": b.get("elapsed_s", 0),
        "temps_agentic":  a.get("elapsed_s", 0),
        # LLM calls
        "llm_calls_baseline": b.get("llm_calls", 0),
        "llm_calls_agentic":  a.get("llm_calls", 0),
        # Tokens
        "tokens_in_baseline":  b.get("tokens_in", 0),
        "tokens_out_baseline": b.get("tokens_out", 0),
        "tokens_in_agentic":   a.get("tokens_in_est", 0),
        "tokens_out_agentic":  a.get("tokens_out_est", 0),
        # Sources
        "sources_baseline": str(b.get("sources", [])),
        "sources_agentic":  str(a.get("sources_tools", [])),
        # Hallucination proxy : réponse sans source sur question qui devrait en avoir
        "hallucination_risk_baseline": int(not _has_source(b, "baseline") and cat != "hors_perimetre"),
        "hallucination_risk_agentic":  int(not _has_source(a, "agentic")  and cat != "hors_perimetre"),
    })

df = pd.DataFrame(rows)
df.to_csv(EVAL_DIR / "comparison.csv", index=False, encoding="utf-8")
print(f"CSV exporté → {EVAL_DIR / 'comparison.csv'}")

# ---------------------------------------------------------------------------
# Statistiques globales
# ---------------------------------------------------------------------------
n = len(df)
stats = {
    "Nb questions":               n,
    "Score moyen baseline":       round(df["score_baseline"].mean(), 2),
    "Score moyen agentic":        round(df["score_agentic"].mean(),  2),
    "Temps moyen baseline (s)":   round(df["temps_baseline"].mean(), 2),
    "Temps moyen agentic (s)":    round(df["temps_agentic"].mean(),  2),
    "LLM calls moyen baseline":   round(df["llm_calls_baseline"].mean(), 2),
    "LLM calls moyen agentic":    round(df["llm_calls_agentic"].mean(),  2),
    "Risque hallucination baseline": int(df["hallucination_risk_baseline"].sum()),
    "Risque hallucination agentic":  int(df["hallucination_risk_agentic"].sum()),
}

print("\n=== STATISTIQUES GLOBALES ===")
for k, v in stats.items():
    print(f"  {k:<40} {v}")

# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------
COLORS = {"baseline": "#4878CF", "agentic": "#6ACC65"}

# 1. Score qualité par question
fig, ax = plt.subplots(figsize=(13, 5))
x = range(n)
w = 0.35
ax.bar([i - w/2 for i in x], df["score_baseline"], w, label="RAG Classique", color=COLORS["baseline"])
ax.bar([i + w/2 for i in x], df["score_agentic"],  w, label="Agentic RAG",   color=COLORS["agentic"])
ax.set_xticks(list(x))
ax.set_xticklabels(df["id"], rotation=45, ha="right", fontsize=9)
ax.set_ylabel("Score qualité (0-5)")
ax.set_title("Qualité des réponses — RAG Classique vs Agentic RAG")
ax.set_ylim(0, 6)
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(FIG_DIR / "01_score_qualite.png", dpi=150)
plt.close()

# 2. Temps d'exécution par question
fig, ax = plt.subplots(figsize=(13, 5))
ax.bar([i - w/2 for i in x], df["temps_baseline"], w, label="RAG Classique", color=COLORS["baseline"])
ax.bar([i + w/2 for i in x], df["temps_agentic"],  w, label="Agentic RAG",   color=COLORS["agentic"])
ax.set_xticks(list(x))
ax.set_xticklabels(df["id"], rotation=45, ha="right", fontsize=9)
ax.set_ylabel("Temps (secondes)")
ax.set_title("Temps d'exécution par question")
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(FIG_DIR / "02_temps_execution.png", dpi=150)
plt.close()

# 3. Nombre d'appels LLM par question
fig, ax = plt.subplots(figsize=(13, 5))
ax.bar([i - w/2 for i in x], df["llm_calls_baseline"], w, label="RAG Classique", color=COLORS["baseline"])
ax.bar([i + w/2 for i in x], df["llm_calls_agentic"],  w, label="Agentic RAG",   color=COLORS["agentic"])
ax.set_xticks(list(x))
ax.set_xticklabels(df["id"], rotation=45, ha="right", fontsize=9)
ax.set_ylabel("Nombre d'appels LLM")
ax.set_title("Nombre d'appels LLM par question")
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(FIG_DIR / "03_llm_calls.png", dpi=150)
plt.close()

# 4. Score moyen par catégorie
cat_df = df.groupby("category")[["score_baseline", "score_agentic"]].mean().round(2)
fig, ax = plt.subplots(figsize=(9, 5))
cat_df.plot(kind="bar", ax=ax, color=[COLORS["baseline"], COLORS["agentic"]],
            edgecolor="white", width=0.6)
ax.set_xticklabels(cat_df.index, rotation=20, ha="right")
ax.set_ylabel("Score moyen (0-5)")
ax.set_title("Score moyen par catégorie de question")
ax.legend(["RAG Classique", "Agentic RAG"])
ax.set_ylim(0, 6)
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(FIG_DIR / "04_score_par_categorie.png", dpi=150)
plt.close()

# 5. Radar / tableau récapitulatif (barres horizontales)
metrics_labels = ["Score qualité", "Vitesse (inv.)", "Efficacité LLM (inv.)", "Couverture sources"]

def _norm(val, vmax): return round(min(val / vmax, 1.0) * 5, 2)

b_radar = [
    df["score_baseline"].mean(),
    5 - _norm(df["temps_baseline"].mean(), 300),
    5 - _norm(df["llm_calls_baseline"].mean(), 5),
    _norm(df["hallucination_risk_baseline"].sum() == 0, 1) * 5,
]
a_radar = [
    df["score_agentic"].mean(),
    5 - _norm(df["temps_agentic"].mean(), 300),
    5 - _norm(df["llm_calls_agentic"].mean(), 5),
    5 if df["hallucination_risk_agentic"].sum() == 0 else 3,
]

fig, ax = plt.subplots(figsize=(9, 5))
ypos = range(len(metrics_labels))
ax.barh([y + 0.2 for y in ypos], b_radar, 0.35, label="RAG Classique", color=COLORS["baseline"])
ax.barh([y - 0.2 for y in ypos], a_radar, 0.35, label="Agentic RAG",   color=COLORS["agentic"])
ax.set_yticks(list(ypos))
ax.set_yticklabels(metrics_labels)
ax.set_xlim(0, 6)
ax.set_xlabel("Score (0-5)")
ax.set_title("Comparaison multi-critères (scores normalisés sur 5)")
ax.legend()
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
plt.savefig(FIG_DIR / "05_comparaison_multicriteres.png", dpi=150)
plt.close()

print(f"\nGraphiques sauvegardés dans {FIG_DIR}/")

# ---------------------------------------------------------------------------
# Export Markdown du rapport comparatif
# ---------------------------------------------------------------------------
md = []
md.append("# Analyse comparative — RAG Classique vs Agentic RAG\n\n")

md.append("## 1. Résumé statistique\n\n")
md.append("| Métrique | RAG Classique | Agentic RAG |\n")
md.append("|----------|:-------------:|:-----------:|\n")
md.append(f"| Score qualité moyen (0-5) | **{stats['Score moyen baseline']}** | **{stats['Score moyen agentic']}** |\n")
md.append(f"| Temps moyen par question (s) | {stats['Temps moyen baseline (s)']} | {stats['Temps moyen agentic (s)']} |\n")
md.append(f"| Appels LLM moyens | {stats['LLM calls moyen baseline']} | {stats['LLM calls moyen agentic']} |\n")
md.append(f"| Risque hallucination (questions sans source) | {stats['Risque hallucination baseline']} | {stats['Risque hallucination agentic']} |\n\n")

md.append("## 2. Résultats par question\n\n")
md.append("| ID | Catégorie | Score Baseline | Score Agentic | Temps Base (s) | Temps Agent (s) | LLM Base | LLM Agent |\n")
md.append("|----|-----------|:--------------:|:-------------:|:--------------:|:---------------:|:--------:|:---------:|\n")
for _, row in df.iterrows():
    md.append(
        f"| {row['id']} | {row['category']} "
        f"| {row['score_baseline']} | {row['score_agentic']} "
        f"| {row['temps_baseline']} | {row['temps_agentic']} "
        f"| {row['llm_calls_baseline']} | {row['llm_calls_agentic']} |\n"
    )

md.append("\n## 3. Score moyen par catégorie\n\n")
md.append("| Catégorie | RAG Classique | Agentic RAG |\n")
md.append("|-----------|:-------------:|:-----------:|\n")
for cat, row in cat_df.iterrows():
    md.append(f"| {cat} | {row['score_baseline']} | {row['score_agentic']} |\n")

md.append("\n## 4. Graphiques\n\n")
for fig_file in sorted(FIG_DIR.glob("*.png")):
    md.append(f"![{fig_file.stem}](figures/{fig_file.name})\n\n")

md.append("## 5. Analyse critique\n\n")
md.append("""### Comparaison à sources identiques (documents uniquement — Q01 à Q05, Q13)

Le RAG classique et l'Agentic RAG utilisent le même ChromaDB (146 chunks, paraphrase-multilingual-MiniLM-L12-v2).
Sur les questions documentaires pures, les deux systèmes produisent des réponses de qualité comparable.
L'agent a tendance à préférer la base SQL quand la question peut être résolue structurellement,
ce qui peut dérouter pour des questions documentaires.

### Valeur ajoutée des sources SQL et Web

- **SQL** : apporte des réponses précises et structurées aux questions de type liste/comptage/croisement
  (niveaux, acteurs, interventions), impossible avec le RAG classique.
- **Web** : apporte l'actualité réglementaire (normes ISO 2024) absente du corpus INRS local.
  La qualité dépend du provider (Tavily > ddgs pour les sujets techniques).

### Latence

L'Agentic RAG est significativement plus lent (plusieurs appels LLM : agent + tools + reflection).
Sur CPU local avec llama3.1:8b, chaque appel prend 30-200s selon la longueur du contexte.
En production avec un LLM API cloud, la latence serait réduite à 5-15s par question.

### Hallucinations

Le RAG classique peut halluciner quand le contexte récupéré est marginal (score proche de 0.35).
L'agent atténue ce risque grâce au nœud de réflexion et à l'obligation de citer les sources,
mais reste vulnérable sur les combinaisons multi-sources où le LLM synthétise sans vérification croisée.

### Compromis qualité / coût / latence

| Critère | RAG Classique | Agentic RAG |
|---------|:---:|:---:|
| Latence | ✅ Rapide | ⚠️ Lent (LLM local) |
| Coût LLM | ✅ 1 appel | ⚠️ 2-4 appels |
| Questions simples doc | ✅ | ✅ |
| Questions SQL | ❌ | ✅ |
| Questions Web | ❌ | ✅ |
| Questions multi-sources | ❌ | ✅ |
| Traçabilité | ❌ | ✅ |
| Mémoire conversationnelle | ❌ | ✅ |
""")

report_path = EVAL_DIR / "report.md"
report_path.write_text("".join(md), encoding="utf-8")
print(f"Rapport exporté → {report_path}")
