"""Définition de l'état partagé du graphe LangGraph (Single Agent)."""
from __future__ import annotations

import operator
from typing import Annotated, Any

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class SourceEntry(TypedDict):
    """Une entrée de source utilisée par l'agent."""
    tool: str          # "documents" | "sql" | "web"
    reference: str     # nom fichier+page, requête SQL, ou URL
    content: str       # extrait du contenu retourné


class TraceEntry(TypedDict):
    """Une étape de traçabilité de l'exécution de l'agent."""
    step: int
    node: str          # "agent" | "tools" | "reflection"
    tool_name: str     # outil appelé (vide si nœud agent/reflection)
    tool_args: dict
    observation: str   # résultat tronqué à 300 caractères
    timestamp: str


class AgentState(TypedDict):
    """État complet du graphe Single Agent."""

    # Historique des messages (géré par add_messages pour l'accumulation correcte)
    messages: Annotated[list[BaseMessage], add_messages]

    # Sources collectées au fil des appels d'outils
    sources: Annotated[list[SourceEntry], operator.add]

    # Trace des actions pour la traçabilité
    trace: Annotated[list[TraceEntry], operator.add]

    # Compteurs de garde-fous
    iterations: int
    reflection_count: int

    # Réponse finale produite par finalize_node
    final_answer: str
