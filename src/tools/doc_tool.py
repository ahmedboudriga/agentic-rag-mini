"""Outil Documents : interroge l'index ChromaDB du projet RAG précédent."""
from langchain_core.tools import tool

from _common import SCORE_THRESHOLD
from retrieval import retrieve


@tool
def search_documents(query: str, k: int = 5) -> str:
    """Recherche dans la base documentaire INRS (maintenance industrielle, prévention des risques).

    Utilise cet outil pour toute question sur les niveaux de maintenance, les types de maintenance,
    les étapes d'une intervention, les risques et les mesures de prévention décrits dans les
    documents de l'INRS (ED 123, ED 129, TI-ED-4337).

    Retourne les extraits pertinents avec leur source (fichier et page) et leur score de similarité.
    """
    chunks = retrieve(query, k=k)
    kept = [c for c in chunks if c["score"] >= SCORE_THRESHOLD]
    if not kept:
        return (
            "Aucun passage pertinent trouvé dans la base documentaire "
            f"(meilleur score : {max((c['score'] for c in chunks), default=0):.3f}, "
            f"seuil : {SCORE_THRESHOLD})."
        )

    lines = []
    for i, c in enumerate(kept, start=1):
        lines.append(
            f"[{i}] source={c['source']} page={c['page']} score={c['score']}\n{c['text']}"
        )
    return "\n\n".join(lines)


if __name__ == "__main__":
    # Test rapide (nécessite le venv avec sentence-transformers + chromadb)
    import sys
    sys.path.insert(0, "src")
    sys.path.insert(0, "src/tools")
    print(search_documents.invoke({"query": "cinq niveaux de maintenance", "k": 3}))
