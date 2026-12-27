"""Graphe LangGraph — Single Agent avec 3 outils, réflexion et garde-fous."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

# --- Chemins ---
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "tools"))

from _common import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, MAX_ITERATIONS
from agent.prompts import REFLECTION_PROMPT, SYSTEM_PROMPT
from agent.state import AgentState, SourceEntry, TraceEntry
from doc_tool import search_documents
from sql_tool import query_sql
from web_tool import search_web

# Mots-clés de domaines clairement hors périmètre — court-circuit avant appel LLM
_HORS_PERIMETRE_KEYWORDS = [
    "pytorch", "tensorflow", "keras", "réseau de neurones", "neural network",
    "machine learning", "deep learning", "programmation python", "javascript",
    "recette", "cuisine", "ingrédient", "capitale de", "géographie", "football",
    "sport", "musique", "cinéma", "météo", "bourse", "cryptomonnaie",
]

def _detect_hors_perimetre(question: str) -> bool:
    """Détecte rapidement les questions clairement hors périmètre sans appeler le LLM."""
    q = question.lower()
    return any(kw in q for kw in _HORS_PERIMETRE_KEYWORDS)


logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Outils et LLM
# ---------------------------------------------------------------------------
TOOLS = [search_documents, query_sql, search_web]
TOOL_NAMES = {t.name for t in TOOLS}


def _build_llm(with_tools: bool = True) -> ChatOpenAI:
    llm = ChatOpenAI(
        model=LLM_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0,
    )
    return llm.bind_tools(TOOLS) if with_tools else llm


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _first_human(messages: list) -> str:
    """Retourne le texte de la première question humaine."""
    for m in messages:
        if isinstance(m, HumanMessage):
            return m.content
    return ""


def _last_ai_text(messages: list) -> str:
    """Retourne le contenu textuel du dernier AIMessage non vide et sans contenu parasite."""
    for m in reversed(messages):
        if not isinstance(m, AIMessage):
            continue
        # Ignorer les messages sans contenu textuel (seulement des tool_calls)
        if not isinstance(m.content, str) or not m.content.strip():
            continue
        # Ignorer les messages qui ne sont que des appels d'outils en JSON brut
        content = m.content.strip()
        if content.startswith('{"name"') or content.startswith('[{"name"'):
            continue
        return content
    return ""


def _sources_summary(sources: list[SourceEntry]) -> str:
    if not sources:
        return "aucune"
    return "; ".join(f"{s['tool']}:{s['reference']}" for s in sources)


def _parse_tool_sources(tool_name: str, observation: str) -> list[SourceEntry]:
    """Extrait des métadonnées de source depuis l'observation brute d'un outil."""
    entries: list[SourceEntry] = []
    if tool_name == "search_documents":
        for line in observation.split("\n"):
            if line.startswith("[") and "source=" in line:
                # format : [N] source=xxx.pdf page=P score=S
                parts = line.split(" ", 1)
                ref = parts[1].strip() if len(parts) > 1 else line
                entries.append(SourceEntry(tool="documents", reference=ref, content=observation[:200]))
    elif tool_name == "query_sql":
        # format : Requête SQL : SELECT ...
        sql_line = next((l for l in observation.split("\n") if "SELECT" in l.upper()), "")
        entries.append(SourceEntry(tool="sql", reference=sql_line.strip(), content=observation[:200]))
    elif tool_name == "search_web":
        for line in observation.split("\n"):
            if line.startswith("URL:"):
                url = line.replace("URL:", "").strip()
                entries.append(SourceEntry(tool="web", reference=url, content=observation[:200]))
    return entries


# ---------------------------------------------------------------------------
# Nœud agent
# ---------------------------------------------------------------------------

def agent_node(state: AgentState) -> dict:
    """Appelle le LLM avec les outils liés. Incrémente le compteur d'itérations."""
    messages = state["messages"]
    iterations = state.get("iterations", 0) + 1

    # Court-circuit programmatique : refus immédiat si question clairement hors périmètre
    question = _first_human(messages)
    if iterations == 1 and _detect_hors_perimetre(question):
        refus = AIMessage(content=(
            "Cette question dépasse le périmètre de ma base de connaissances "
            "en maintenance industrielle et prévention des risques."
        ))
        return {
            "messages": [refus],
            "iterations": iterations,
            "trace": [TraceEntry(step=iterations, node="agent", tool_name="",
                                 tool_args={}, observation="refus hors-périmètre (détection rapide)",
                                 timestamp=_now())],
        }

    # Injecter le system prompt si absent
    if not any(isinstance(m, SystemMessage) for m in messages):
        system = SystemMessage(content=SYSTEM_PROMPT.format(max_iterations=MAX_ITERATIONS))
        messages = [system] + list(messages)

    llm = _build_llm(with_tools=True)
    response = llm.invoke(messages)

    trace_entry = TraceEntry(
        step=iterations,
        node="agent",
        tool_name="",
        tool_args={},
        observation=response.content[:300] if isinstance(response.content, str) else "",
        timestamp=_now(),
    )

    logger.info("[agent_node] itération=%d tool_calls=%s", iterations,
                bool(getattr(response, "tool_calls", None)))

    return {
        "messages": [response],
        "iterations": iterations,
        "trace": [trace_entry],
    }


# ---------------------------------------------------------------------------
# Nœud tools (ToolNode LangGraph + enrichissement de la trace)
# ---------------------------------------------------------------------------

_tool_node = ToolNode(TOOLS)


def tools_node(state: AgentState) -> dict:
    """Exécute les outils demandés et collecte sources + trace.

    Toute exception levée par un outil est interceptée et convertie en
    ToolMessage d'erreur pour que le graphe ne plante pas.
    """
    try:
        result = _tool_node.invoke(state)
        new_messages: list[ToolMessage] = result.get("messages", [])
    except Exception as exc:
        last_ai = next(
            (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)), None
        )
        tool_calls = getattr(last_ai, "tool_calls", []) or []
        fallback_id = tool_calls[0]["id"] if tool_calls else "error"
        fallback_name = tool_calls[0]["name"] if tool_calls else "unknown"
        error_msg = ToolMessage(
            content=f"Erreur outil '{fallback_name}' : {exc}",
            tool_call_id=fallback_id,
            name=fallback_name,
        )
        logger.error("[tools_node] exception non attrapée : %s", exc)
        new_messages = [error_msg]

    new_sources: list[SourceEntry] = []
    new_trace: list[TraceEntry] = []
    iterations = state.get("iterations", 0)

    # Récupérer les tool_calls du dernier AIMessage pour avoir args + noms
    last_ai = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)),
        None,
    )
    tool_calls = getattr(last_ai, "tool_calls", []) or []
    tc_map = {tc["id"]: tc for tc in tool_calls} if tool_calls else {}

    for tm in new_messages:
        if not isinstance(tm, ToolMessage):
            continue
        tc = tc_map.get(tm.tool_call_id, {})
        tool_name = tc.get("name", tm.name or "")
        tool_args = tc.get("args", {})
        observation = tm.content if isinstance(tm.content, str) else str(tm.content)

        # Garde-fou : rejeter les outils non autorisés (ne devrait pas arriver)
        if tool_name and tool_name not in TOOL_NAMES:
            logger.warning("[tools_node] outil non autorisé ignoré : %s", tool_name)
            continue

        new_sources.extend(_parse_tool_sources(tool_name, observation))
        new_trace.append(TraceEntry(
            step=iterations,
            node="tools",
            tool_name=tool_name,
            tool_args=tool_args,
            observation=observation[:300],
            timestamp=_now(),
        ))
        logger.info("[tools_node] outil=%s args=%s obs=%s", tool_name, tool_args, observation[:80])

    return {
        "messages": new_messages,
        "sources": new_sources,
        "trace": new_trace,
    }


# ---------------------------------------------------------------------------
# Nœud réflexion
# ---------------------------------------------------------------------------

def reflection_node(state: AgentState) -> dict:
    """Vérifie la qualité de la dernière réponse. Incrémente reflection_count."""
    messages = state["messages"]
    reflection_count = state.get("reflection_count", 0) + 1
    iterations = state.get("iterations", 0)

    question = _first_human(messages)
    last_answer = _last_ai_text(messages)
    sources_summary = _sources_summary(state.get("sources", []))

    prompt = REFLECTION_PROMPT.format(
        question=question,
        last_message=last_answer,
        sources_summary=sources_summary,
    )

    llm_plain = _build_llm(with_tools=False)
    verdict_msg = llm_plain.invoke(prompt)
    verdict = verdict_msg.content.strip().upper() if isinstance(verdict_msg.content, str) else "VALIDE"
    # Normaliser : garder seulement le premier mot
    verdict = verdict.split()[0] if verdict.split() else "VALIDE"

    new_messages = [SystemMessage(content=f"__REFLECTION_VERDICT__:{verdict}")]

    # Si REFORMULER, ajouter un message humain explicite pour guider la reformulation
    if verdict == "REFORMULER" and iterations < MAX_ITERATIONS:
        new_messages.append(HumanMessage(
            content=f"[Reformulation demandée] Les outils ont retourné des résultats (sources : {sources_summary}). "
                    f"Utilise ces résultats pour répondre directement à la question originale en français, "
                    f"en citant tes sources. Question : {question}"
        ))

    trace_entry = TraceEntry(
        step=iterations,
        node="reflection",
        tool_name="",
        tool_args={},
        observation=f"verdict={verdict} (reflection #{reflection_count})",
        timestamp=_now(),
    )

    logger.info("[reflection_node] verdict=%s reflection_count=%d", verdict, reflection_count)

    return {
        "reflection_count": reflection_count,
        "trace": [trace_entry],
        "messages": new_messages,
    }


# ---------------------------------------------------------------------------
# Nœud finalisation
# ---------------------------------------------------------------------------

def finalize_node(state: AgentState) -> dict:
    """Extrait la réponse finale et nettoie les messages de contrôle internes."""
    messages = state["messages"]
    # Filtrer les messages de contrôle internes (__REFLECTION_VERDICT__)
    clean_messages = [
        m for m in messages
        if not (isinstance(m, SystemMessage) and "__REFLECTION_VERDICT__" in (m.content or ""))
    ]

    # Chercher la meilleure réponse : le dernier AIMessage valide (non vide, non JSON parasite)
    final_answer = ""
    _json_patterns = ['{"name"', '[{"name"', 'assistant\n{', 'assistant\n[']
    for m in reversed(clean_messages):
        if not isinstance(m, AIMessage):
            continue
        if not isinstance(m.content, str) or not m.content.strip():
            continue
        content = m.content.strip()
        # Ignorer les messages qui sont des tool calls en JSON brut
        if any(content.startswith(p) or content == "assistant\n" + p.lstrip() for p in _json_patterns):
            continue
        if content.lower().startswith("assistant"):
            # Nettoyer le préfixe "assistant\n" parfois ajouté par le modèle
            content = content[len("assistant"):].strip()
        if len(content) > 10:  # Ignorer les réponses trop courtes
            final_answer = content
            break

    if not final_answer:
        final_answer = "Je ne dispose pas d'informations suffisantes pour répondre à cette question."

    # Nettoyer les marqueurs internes qui auraient filtré
    import re as _re
    final_answer = _re.sub(r"__REFLECTION_VERDICT__:\w+\.?\s*", "", final_answer).strip()
    if final_answer.lower().startswith("réponse finale :"):
        final_answer = final_answer[len("réponse finale :"):].strip()

    trace_entry = TraceEntry(
        step=state.get("iterations", 0),
        node="finalize",
        tool_name="",
        tool_args={},
        observation=f"réponse finale ({len(final_answer)} caractères)",
        timestamp=_now(),
    )

    logger.info("[finalize_node] réponse=%d chars sources=%d", len(final_answer), len(state.get("sources", [])))

    return {
        "final_answer": final_answer,
        "messages": clean_messages,
        "trace": [trace_entry],
    }


# ---------------------------------------------------------------------------
# Routage conditionnel
# ---------------------------------------------------------------------------

def route_after_agent(state: AgentState) -> str:
    """Après le nœud agent : aller vers tools si tool_calls, sinon vers reflection."""
    last_ai = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)),
        None,
    )
    if last_ai and getattr(last_ai, "tool_calls", None):
        return "tools"
    return "reflection"


def route_after_reflection(state: AgentState) -> str:
    """Après la réflexion : finalize si VALIDE ou limite atteinte, sinon retour agent."""
    iterations = state.get("iterations", 0)
    reflection_count = state.get("reflection_count", 0)

    # Chercher le dernier verdict
    verdict = "VALIDE"
    for m in reversed(state["messages"]):
        if isinstance(m, SystemMessage) and "__REFLECTION_VERDICT__:" in (m.content or ""):
            verdict = m.content.split("__REFLECTION_VERDICT__:")[1].strip().split()[0].upper()
            break

    # Si la réponse de l'agent est un refus hors-périmètre, finaliser immédiatement
    last_answer = _last_ai_text(state["messages"])
    _refus_patterns = ["dépasse le périmètre", "hors de mon périmètre", "ne relève pas de"]
    if any(p in last_answer.lower() for p in _refus_patterns):
        logger.info("[route_after_reflection] refus hors-périmètre détecté → finalize")
        return "finalize"

    # Garde-fous : forcer la finalisation si trop d'itérations ou de réflexions
    if iterations >= MAX_ITERATIONS or reflection_count >= 2:
        logger.info("[route_after_reflection] limite atteinte → finalize (iter=%d refl=%d)", iterations, reflection_count)
        return "finalize"

    if verdict == "VALIDE":
        return "finalize"

    logger.info("[route_after_reflection] REFORMULER → retour agent (iter=%d)", iterations)
    return "agent"


# ---------------------------------------------------------------------------
# Construction du graphe
# ---------------------------------------------------------------------------

def build_graph(checkpointer=None):
    """Construit et compile le graphe LangGraph Single Agent."""
    builder = StateGraph(AgentState)

    builder.add_node("agent", agent_node)
    builder.add_node("tools", tools_node)
    builder.add_node("reflection", reflection_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "reflection": "reflection"})
    builder.add_edge("tools", "agent")
    builder.add_conditional_edges("reflection", route_after_reflection, {"finalize": "finalize", "agent": "agent"})
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=checkpointer)


# Instance partagée avec mémoire (MemorySaver pour la mémoire conversationnelle)
_checkpointer = MemorySaver()
graph = build_graph(checkpointer=_checkpointer)
