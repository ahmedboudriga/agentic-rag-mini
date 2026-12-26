"""Config commune aux outils : chemins, LLM OpenAI-compatible, env."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT / ".env")

# --- LLM (Ollama local par défaut, API compatible OpenAI) ---
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
# Modèle principal (agent, doit supporter tool-calling : llama3.1:8b, qwen3)
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")
# Modèle SQL (NL->SQL, pas de tool-calling requis : gemma3:4b ok)
LLM_SQL_MODEL = os.getenv("LLM_SQL_MODEL", LLM_MODEL)

# --- SQL ---
SQL_DB_PATH = Path(os.getenv("SQL_DB_PATH", str(ROOT / "data" / "agentic.db")))

# --- Web ---
WEB_SEARCH_PROVIDER = os.getenv("WEB_SEARCH_PROVIDER", "duckduckgo").lower()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

# --- Agent ---
MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "6"))

# --- RAG ---
SCORE_THRESHOLD = 0.35
NO_ANSWER = (
    "Je ne peux pas répondre : les documents du corpus ne contiennent "
    "pas d'information suffisante sur cette question."
)

# Permet d'importer les modules du RAG copiés (loader/chunking/indexing/retrieval)
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
