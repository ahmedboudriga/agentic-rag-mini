# Agentic RAG — Assistant multi-sources (Documents + SQL + Web)

Mini-projet du module **Prompt Engineering & Agentic IA** (5ème année Génie Informatique DS, AU 2026/2027, Dr Ing Rihab Laajili).

Évolution du mini-projet RAG classique vers un système **agentique** capable de sélectionner, d'interroger et de combiner plusieurs sources d'information de manière autonome :
- **Documents** : retriever ChromaDB du projet RAG précédent (corpus INRS maintenance industrielle)
- **SQL** : base SQLite relationnelle (3 tables avec clés étrangères), requêtes générées dynamiquement en lecture seule
- **Web** : recherche externe (Tavily / DuckDuckGo) avec identification des sources

## Architecture

_(à compléter — Architecture 1 Single Agent, puis Architecture 2 Multi-Agent en bonus)_

## Installation

```bash
git clone https://github.com/AhmedBoudriga/agentic-rag-mini.git
cd agentic-rag-mini
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 scripts/init_db.py
EDF
