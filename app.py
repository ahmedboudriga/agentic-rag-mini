"""Interface Streamlit — Agentic RAG multi-sources (Architecture 1 : Single Agent)."""
import sys
import uuid
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "tools"))

from agent.run import run_agent

# ---------------------------------------------------------------------------
# Configuration de la page
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Agentic RAG — Maintenance Industrielle",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Session state — initialisation
# ---------------------------------------------------------------------------
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "history" not in st.session_state:
    # Chaque entrée : {"question": str, "answer": str, "sources": list, "trace": list,
    #                  "iterations": int, "reflection_count": int, "elapsed_s": float}
    st.session_state.history = []

# ---------------------------------------------------------------------------
# Sidebar — configuration et statut
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("⚙️ Configuration")

    st.subheader("🤖 Modèle LLM")
    from _common import LLM_MODEL, LLM_SQL_MODEL, MAX_ITERATIONS, WEB_SEARCH_PROVIDER
    st.info(f"Agent : `{LLM_MODEL}`\nSQL : `{LLM_SQL_MODEL}`")

    st.subheader("🔍 Recherche Web")
    st.info(f"Provider : `{WEB_SEARCH_PROVIDER}`")

    st.subheader("🗂️ Base documentaire")
    try:
        import chromadb
        from _common import ROOT as PROJ_ROOT
        client = chromadb.PersistentClient(path=str(PROJ_ROOT / "chroma_db"))
        col = client.get_collection("maintenance_industrielle")
        nb_vecteurs = col.count()
        st.success(f"ChromaDB : **{nb_vecteurs}** chunks")
    except Exception:
        st.warning("ChromaDB : non accessible")

    st.subheader("🗃️ Base SQL")
    try:
        import sqlite3
        from _common import SQL_DB_PATH
        conn = sqlite3.connect(f"file:{SQL_DB_PATH}?mode=ro", uri=True)
        nb_docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        nb_lvl  = conn.execute("SELECT COUNT(*) FROM maintenance_levels").fetchone()[0]
        nb_int  = conn.execute("SELECT COUNT(*) FROM interventions").fetchone()[0]
        conn.close()
        st.success(f"documents : {nb_docs} | niveaux : {nb_lvl} | interventions : {nb_int}")
    except Exception:
        st.warning("SQLite : non accessible")

    st.subheader("🔁 Garde-fous")
    st.info(f"Max itérations : `{MAX_ITERATIONS}`\nMax réflexions : `2`\nSeuil doc : `0.35`")

    st.divider()
    if st.button("🗑️ Réinitialiser la conversation", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.history = []
        st.rerun()

    st.caption(f"Thread : `{st.session_state.thread_id[:8]}…`")

# ---------------------------------------------------------------------------
# En-tête principal
# ---------------------------------------------------------------------------
st.title("🔧 Assistant Agentic RAG — Maintenance Industrielle")
st.caption(
    "Sources : 📄 Documents INRS (ed123, ed129, TI-ED-4337) · 🗃️ Base SQL · 🌐 Web (Tavily)"
)
st.divider()

# ---------------------------------------------------------------------------
# Affichage de l'historique
# ---------------------------------------------------------------------------
for entry in st.session_state.history:
    with st.chat_message("user"):
        st.write(entry["question"])

    with st.chat_message("assistant"):
        st.write(entry["answer"])

        # --- Sources ---
        sources = entry.get("sources", [])
        if sources:
            with st.expander(f"📚 Sources utilisées ({len(sources)})", expanded=False):
                docs  = [s for s in sources if s["tool"] == "documents"]
                sqls  = [s for s in sources if s["tool"] == "sql"]
                webs  = [s for s in sources if s["tool"] == "web"]

                if docs:
                    st.markdown("**📄 Documents INRS**")
                    for s in docs:
                        st.markdown(f"- `{s['reference']}`")

                if sqls:
                    st.markdown("**🗃️ Base SQL**")
                    for s in sqls:
                        query_text = s["reference"]
                        st.code(query_text, language="sql")
                        # Afficher le contenu tabulaire si disponible
                        raw = s.get("content", "")
                        lines = [l for l in raw.split("\n") if "|" in l]
                        if lines:
                            st.text("\n".join(lines[:10]))

                if webs:
                    st.markdown("**🌐 Web**")
                    for s in webs:
                        url = s["reference"]
                        st.markdown(f"- [{url}]({url})")

        # --- Trace ---
        trace = entry.get("trace", [])
        if trace:
            meta = (
                f"⏱ {entry['elapsed_s']}s · "
                f"🔁 {entry['iterations']} itérations · "
                f"🪞 {entry['reflection_count']} réflexions"
            )
            with st.expander(f"🔍 Trace d'exécution — {meta}", expanded=False):
                for t in trace:
                    icon = {"agent": "🤖", "tools": "🛠️", "reflection": "🪞", "finalize": "✅"}.get(t["node"], "▸")
                    tool_info = f" → `{t['tool_name']}`" if t["tool_name"] else ""
                    st.markdown(f"`{t['timestamp']}` {icon} **{t['node']}**{tool_info}")
                    if t["observation"]:
                        st.caption(t["observation"][:200])

# ---------------------------------------------------------------------------
# Zone de saisie
# ---------------------------------------------------------------------------
question = st.chat_input("Posez votre question sur la maintenance industrielle…")

if question:
    # Afficher la question immédiatement
    with st.chat_message("user"):
        st.write(question)

    # Appel de l'agent avec spinner
    with st.chat_message("assistant"):
        with st.spinner("L'agent recherche dans vos sources…"):
            try:
                result = run_agent(question, thread_id=st.session_state.thread_id)
            except Exception as e:
                st.error(f"Erreur inattendue : {e}")
                st.stop()

        # Afficher la réponse
        st.write(result["answer"])

        # Sources
        sources = result.get("sources", [])
        if sources:
            with st.expander(f"📚 Sources utilisées ({len(sources)})", expanded=True):
                docs  = [s for s in sources if s["tool"] == "documents"]
                sqls  = [s for s in sources if s["tool"] == "sql"]
                webs  = [s for s in sources if s["tool"] == "web"]

                if docs:
                    st.markdown("**📄 Documents INRS**")
                    for s in docs:
                        st.markdown(f"- `{s['reference']}`")

                if sqls:
                    st.markdown("**🗃️ Base SQL**")
                    for s in sqls:
                        st.code(s["reference"], language="sql")
                        raw = s.get("content", "")
                        lines = [l for l in raw.split("\n") if "|" in l]
                        if lines:
                            st.text("\n".join(lines[:10]))

                if webs:
                    st.markdown("**🌐 Web**")
                    for s in webs:
                        url = s["reference"]
                        st.markdown(f"- [{url}]({url})")

        # Trace
        trace = result.get("trace", [])
        if trace:
            meta = (
                f"⏱ {result['elapsed_s']}s · "
                f"🔁 {result['iterations']} itérations · "
                f"🪞 {result['reflection_count']} réflexions"
            )
            with st.expander(f"🔍 Trace d'exécution — {meta}", expanded=False):
                for t in trace:
                    icon = {"agent": "🤖", "tools": "🛠️", "reflection": "🪞", "finalize": "✅"}.get(t["node"], "▸")
                    tool_info = f" → `{t['tool_name']}`" if t["tool_name"] else ""
                    st.markdown(f"`{t['timestamp']}` {icon} **{t['node']}**{tool_info}")
                    if t["observation"]:
                        st.caption(t["observation"][:200])

    # Sauvegarder dans l'historique
    st.session_state.history.append({
        "question":         question,
        "answer":           result["answer"],
        "sources":          result["sources"],
        "trace":            result["trace"],
        "iterations":       result["iterations"],
        "reflection_count": result["reflection_count"],
        "elapsed_s":        result["elapsed_s"],
    })
