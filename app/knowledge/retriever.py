from dataclasses import dataclass
from pathlib import Path

import httpx

from app.config import APPROVED_DOCS_DIR, settings


@dataclass
class Snippet:
    source: str
    text: str
    score: float = 0.0


def _local_search(query: str, k: int = 4) -> list[Snippet]:
    """Keyword fallback over approved_docs/. Used when mock_mode=True or you.com fails."""
    terms = [t.lower() for t in query.split() if len(t) > 2]
    results: list[Snippet] = []
    for path in APPROVED_DOCS_DIR.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        score = sum(text.lower().count(t) for t in terms)
        if score > 0:
            results.append(Snippet(source=path.name, text=text, score=float(score)))
    results.sort(key=lambda s: s.score, reverse=True)
    return results[:k]


def _you_search(query: str, k: int = 4) -> list[Snippet]:
    """Query the you.com Search API (GET ydc-index.io/v1/search).

    Docs: https://docs.you.com/api-reference/search/v1-search
    Response shape: results.web[].{title, url, snippets[], description}

    Note: you.com Search is a general web index, not scoped to company docs.
    We prefix the query with the onboarding domain and also union with local
    approved-docs hits so the LLM always sees company-sourced context.
    """
    local_hits = _local_search(query, k)

    if not settings.you_api_key:
        return local_hits

    try:
        resp = httpx.get(
            settings.you_base_url,
            headers={"X-API-Key": settings.you_api_key},
            params={"query": f"employee onboarding guidance: {query}", "count": k},
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
    except (httpx.HTTPError, ValueError):
        return local_hits

    web_hits: list[Snippet] = []
    for hit in (data.get("results", {}).get("web") or [])[:k]:
        text = " ".join(hit.get("snippets") or []) or hit.get("description", "")
        if text:
            web_hits.append(Snippet(source=hit.get("url", "you.com"), text=text))

    return local_hits + web_hits


def retrieve(query: str, k: int = 4) -> list[Snippet]:
    if settings.mock_mode:
        return _local_search(query, k)
    return _you_search(query, k)


def format_context(snippets: list[Snippet]) -> str:
    if not snippets:
        return "(no relevant context found in approved documents)"
    return "\n\n".join(f"[Source: {s.source}]\n{s.text}" for s in snippets)
