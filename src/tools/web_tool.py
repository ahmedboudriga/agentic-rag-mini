"""Outil Web : recherche externe (Tavily ou DuckDuckGo) avec identification des sources."""
from langchain_core.tools import tool

from _common import TAVILY_API_KEY, WEB_SEARCH_PROVIDER


def _search_tavily(query: str, max_results: int = 5) -> list[dict]:
    """Recherche via l'API Tavily (recommandée, nécessite TAVILY_API_KEY)."""
    from tavily import TavilyClient

    if not TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY manquante dans .env")
    client = TavilyClient(api_key=TAVILY_API_KEY)
    res = client.search(query, max_results=max_results)
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")}
        for r in res.get("results", [])
    ]


def _search_ddg(query: str, max_results: int = 5) -> list[dict]:
    """Recherche via DuckDuckGo (fallback sans clé API, utilise le package ddgs)."""
    from ddgs import DDGS

    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results, backend="lite"):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "content": r.get("body", ""),
            })
    return results


@tool
def search_web(query: str) -> str:
    """Recherche sur le Web des informations externes et actualisées.

    Utilise cet outil pour les questions qui ne sont pas couvertes par les documents INRS
    ni par la base SQL : actualités, normes récentes, réglementation à jour, retours
    d'expérience, comparaisons avec d'autres sources, etc.

    Retourne les résultats avec leur titre, leur URL et un extrait de contenu.
    """
    try:
        if WEB_SEARCH_PROVIDER == "tavily" and TAVILY_API_KEY:
            results = _search_tavily(query)
        else:
            # Fallback DuckDuckGo
            results = _search_ddg(query)
    except Exception as e:
        return f"Erreur de recherche Web ({WEB_SEARCH_PROVIDER}) : {e}"

    if not results:
        return f"Aucun résultat Web pour : {query}"

    lines = []
    for i, r in enumerate(results, start=1):
        lines.append(f"[{i}] {r['title']}\nURL: {r['url']}\n{r['content'][:500]}")
    return "\n\n".join(lines)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "src")
    sys.path.insert(0, "src/tools")
    print(search_web.invoke({"query": "normes maintenance industrielle INRS 2024"}))
