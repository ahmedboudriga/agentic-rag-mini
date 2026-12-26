"""Outil SQL : génère et exécute une requête SQLite en lecture seule à partir du langage naturel."""
import re
import sqlite3

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from sqlparse import parse as sql_parse
from sqlparse.sql import Statement
from sqlparse.tokens import DML, Keyword

from _common import LLM_API_KEY, LLM_BASE_URL, LLM_SQL_MODEL, SQL_DB_PATH

SCHEMA_DESCRIPTION = """
Tables de la base SQLite `agentic.db` (thématique : maintenance industrielle / prévention des risques INRS) :

1. documents(id PK, filename UNIQUE, title, publisher, year, pages_count)
   - Les 3 documents INRS du corpus : TI-ED-4337.pdf, ed123.pdf, ed129.pdf

2. maintenance_levels(id PK, level 1..5, name, description, typical_actor, doc_id FK->documents.id)
   - Les 5 niveaux de maintenance (N1 routine -> N5 stratégique)

3. interventions(id PK, code UNIQUE, label, risk_category, prevention_measures, maintenance_level_id FK->maintenance_levels.id)
   - Types d'intervention (consignation, hauteur, plain-pied, électrique, mécanique, chimique)
   - Chaque intervention est rattachée à un niveau de maintenance.
"""

SQL_PROMPT = """Tu es un expert SQL. Génère UNE requête SQLite valide (SELECT uniquement) pour répondre à la question.

{SCHEMA}

Règles strictes :
- Une seule requête, terminée par un point-virgule.
- SELECT uniquement (pas d'INSERT/UPDATE/DELETE/DROP/ALTER/PRAGMA).
- Utilise les jointures quand la question porte sur plusieurs tables.
- Utilise des agrégations (COUNT, AVG, GROUP BY) si utile.
- Réponds UNIQUEMENT par la requête SQL, sans explication, sans markdown.

Question : {question}
SQL :"""


def _llm():
    return ChatOpenAI(
        model=LLM_SQL_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0,
    )


def _is_read_only(sql: str) -> bool:
    """Vérifie que la requête est un SELECT unique et ne contient pas de DDL/DML."""
    try:
        stmts = [s for s in sql_parse(sql) if isinstance(s, Statement) and s.get_type() != "UNKNOWN"]
    except Exception:
        return False
    if len(stmts) != 1:
        return False
    stmt = stmts[0]
    if stmt.get_type() != "SELECT":
        return False
    forbidden = {"INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "PRAGMA", "ATTACH", "DETACH"}
    for token in stmt.flatten():
        if token.ttype in (DML, Keyword) and token.value.upper() in forbidden:
            return False
    return True


def _clean_sql(text: str) -> str:
    """Extrait la première instruction SELECT de la réponse brute du LLM.

    Gère les cas où le modèle ajoute un préfixe textuel, du markdown ```sql ... ```,
    ou des mots parasites avant le SELECT.
    """
    text = text.strip()
    # Supprimer les blocs markdown ```sql ... ``` ou ``` ... ```
    text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    # Extraire à partir du premier mot-clé SELECT (au cas où le LLM préfixe avec du texte)
    match = re.search(r"(?i)\bSELECT\b", text)
    if match:
        text = text[match.start():]
    return text.strip()


def _run_select(sql: str, max_rows: int = 50) -> tuple[list[str], list[tuple]]:
    conn = sqlite3.connect(f"file:{SQL_DB_PATH}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    try:
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows)
        return cols, rows
    finally:
        conn.close()


@tool
def query_sql(question: str) -> str:
    """Interroge la base SQL relationnelle (SQLite) sur la maintenance industrielle.

    Utilise cet outil pour les questions structurées : lister les niveaux de maintenance,
    compter les interventions par niveau, trouver les mesures de prévention pour un risque,
    croiser les documents et les niveaux, etc.

    La requête SQL est générée automatiquement à partir de la question en langage naturel,
    validée en lecture seule, puis exécutée.
    """
    prompt = SQL_PROMPT.format(SCHEMA=SCHEMA_DESCRIPTION, question=question)
    try:
        sql = _clean_sql(_llm().invoke(prompt).content)
    except Exception as e:
        return f"Erreur lors de la génération SQL : {e}"

    if not _is_read_only(sql):
        return f"Requête refusée (non read-only ou invalide) : {sql}"

    try:
        cols, rows = _run_select(sql)
    except Exception as e:
        return f"Requête SQL : {sql}\nErreur d'exécution : {e}"

    if not rows:
        return f"Requête SQL : {sql}\nAucun résultat."

    header = " | ".join(cols)
    body = "\n".join(" | ".join("" if v is None else str(v) for v in row) for row in rows)
    return f"Requête SQL : {sql}\n\n{header}\n{body}"


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "src")
    sys.path.insert(0, "src/tools")
    print(query_sql.invoke({"question": "Combien d'interventions par niveau de maintenance ?"}))
