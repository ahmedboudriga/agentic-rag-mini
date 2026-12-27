# Agentic RAG — Assistant multi-sources (Documents + SQL + Web)

> Mini-projet — Module **Prompt Engineering & Agentic IA**  
> 5ème Année Génie Informatique DS · AU 2026/2027  
> Enseignante : Dr Ing Rihab Laajili

Évolution d'un RAG classique vers un système **agentique** capable de sélectionner, d'interroger et de combiner trois sources d'information de manière autonome sur la thématique de la **maintenance industrielle et prévention des risques (INRS)**.

---

## Architecture — Single Agent (Architecture 1)

```
         Utilisateur
              |
        Agent unique (llama3.1:8b + LangGraph)
     _________|_________
    |         |         |
Doc Tool  SQL Tool  Web Tool
(ChromaDB) (SQLite)  (Tavily/ddgs)
```

**Graphe LangGraph :**
```
START → agent → [tool_calls?] → tools → agent
              ↓
           reflection → [VALIDE] → finalize → END
                      ↓ [REFORMULER]
                      agent (reformulation guidée)
```

---

## Structure du projet

```
agentic-rag-mini/
├── app.py                      # Interface Streamlit
├── requirements.txt
├── data/
│   ├── agentic.db              # Base SQLite (3 tables)
│   ├── ed123.pdf               # Corpus INRS
│   ├── ed129.pdf
│   └── TI-ED-4337.pdf
├── chroma_db/                  # Vecteurs ChromaDB (146 chunks)
├── scripts/
│   └── init_db.py              # Création et alimentation de la DB SQL
├── src/
│   ├── tools/
│   │   ├── _common.py          # Config commune (env, LLM, chemins)
│   │   ├── doc_tool.py         # Outil Documents (ChromaDB)
│   │   ├── sql_tool.py         # Outil SQL (NL→SQL, lecture seule)
│   │   └── web_tool.py         # Outil Web (Tavily / ddgs)
│   └── agent/
│       ├── state.py            # AgentState TypedDict
│       ├── prompts.py          # System prompt + prompt réflexion
│       ├── graph.py            # Graphe LangGraph compilé
│       └── run.py              # run_agent(question, thread_id)
├── tests/
│   ├── test_functional.py      # 11 tests fonctionnels (11/11 PASS)
│   ├── resultats.json
│   └── tests_resultats.md
└── eval/
    ├── questions.json          # 15 questions communes
    ├── run_baseline.py         # Évaluation RAG classique
    ├── run_agentic.py          # Évaluation Agentic RAG
    ├── compare.py              # Comparaison + graphiques
    ├── report.md               # Rapport comparatif
    ├── comparison.csv
    ├── baseline_results.json
    ├── agentic_results.json
    └── figures/                # 5 graphiques PNG
```

---

## Installation

### Prérequis

- Python 3.12+
- [Ollama](https://ollama.com) avec les modèles `llama3.1:8b` et `gemma3:4b`
- Clé API [Tavily](https://tavily.com) (gratuite) — optionnelle, fallback ddgs disponible

### Étapes

```bash
# 1. Cloner le dépôt
git clone https://github.com/ahmedboudriga/agentic-rag-mini.git
cd agentic-rag-mini

# 2. Créer l'environnement virtuel
python3 -m venv .venv
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer l'environnement
cp .env.example .env   # si disponible, sinon créer .env manuellement
```

### Configuration `.env`

Créer un fichier `.env` à la racine :

```env
# LLM (Ollama local)
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=llama3.1:8b
LLM_SQL_MODEL=gemma3:4b

# Web Search
TAVILY_API_KEY=tvly-VOTRE_CLE_ICI
WEB_SEARCH_PROVIDER=tavily   # ou "duckduckgo"

# SQL
SQL_DB_PATH=data/agentic.db

# Agent
MAX_ITERATIONS=6
```

### Vérifier Ollama

```bash
ollama list   # doit afficher llama3.1:8b et gemma3:4b
curl http://localhost:11434/v1/models
```

### Initialiser la base SQL

```bash
python scripts/init_db.py
```

---

## Lancement

### Interface Streamlit

```bash
source .venv/bin/activate
streamlit run app.py
# → http://localhost:8501
```

### CLI rapide (test agent)

```bash
cd agentic-rag-mini
source .venv/bin/activate
python -c "
import sys; sys.path.insert(0,'src'); sys.path.insert(0,'src/tools')
from agent.run import run_agent
r = run_agent('Quels sont les cinq niveaux de maintenance industrielle ?')
print(r['answer'])
"
```

---

## Tests fonctionnels

```bash
source .venv/bin/activate
python tests/test_functional.py
```

**Résultats : 11/11 PASS**

| Test | Scénario | Résultat |
|------|----------|----------|
| T1 | DOC seule | ✅ |
| T2 | SQL seule | ✅ |
| T3 | WEB seule | ✅ |
| T4 | DOC + SQL | ✅ |
| T5 | DOC + WEB | ✅ |
| T6 | SQL + WEB | ✅ |
| T7 | 3 sources  | ✅ |
| T8 | Infructueux | ✅ |
| T9 | Hors périmètre | ✅ |
| T10 | Hors périmètre (tech) | ✅ |
| T11 | Mémoire conversationnelle | ✅ |

---

## Analyse comparative

```bash
# Évaluation RAG classique (nécessite ~/rag-mini/)
python eval/run_baseline.py

# Évaluation Agentic RAG
python eval/run_agentic.py

# Comparaison + graphiques
python eval/compare.py
# → eval/report.md + eval/figures/*.png
```

**Résultats clés (15 questions) :**

| Métrique | RAG Classique | Agentic RAG |
|----------|:---:|:---:|
| Score qualité moyen (0-5) | 3.4 | **4.93** |
| Temps moyen par question | 49s | 164s |
| Appels LLM moyens | 0.87 | 3.33 |
| Risque hallucination | 5 cas | **0 cas** |

---

## Choix techniques

| Composant | Choix | Raison |
|-----------|-------|--------|
| LLM agent | `llama3.1:8b` (Ollama) | Supporte le tool-calling natif |
| LLM SQL | `gemma3:4b` (Ollama) | Suffisant pour NL→SQL, plus rapide |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` | Réutilisation du ChromaDB existant |
| Vector store | ChromaDB persistant | Déjà indexé (146 chunks, similarité cosinus) |
| Graph | LangGraph StateGraph | Contrôle fin du flux agent/tools/reflection |
| Mémoire | MemorySaver (LangGraph) | Mémoire conversationnelle par thread_id |
| SQL | SQLite + SQLAlchemy | Léger, lecture seule (mode=ro + PRAGMA) |
| Web | Tavily (priorité) / ddgs (fallback) | Tavily plus fiable sur sujets techniques |

---

## Garde-fous (Guardrails)

- **Hors périmètre** : détection rapide par mots-clés (~3s) + refus LLM
- **SQL** : validation `sqlparse` SELECT uniquement + `mode=ro` + `PRAGMA query_only=ON`
- **Documents** : seuil de pertinence `SCORE_THRESHOLD = 0.35`
- **Itérations** : `MAX_ITERATIONS = 6`, `reflection_count ≤ 2`
- **Outils** : whitelist `{search_documents, query_sql, search_web}`
- **Erreurs** : try/except dans `tools_node` → `ToolMessage` d'erreur propre

---

## Dépendances principales

```
langchain>=0.3
langchain-openai>=0.2
langgraph>=0.2
chromadb>=0.5
sentence-transformers>=3.0
sqlparse>=0.5
tavily-python>=0.5
ddgs>=9.0
streamlit>=1.38
matplotlib>=3.8
pandas>=2.2
```

---

## Auteur

Ahmed Boudriga — 5ème Année Génie Informatique DS  
Module Prompt Engineering & Agentic IA · AU 2026/2027
