import httpx

from src.config import settings

OPENALEX_BASE = "https://api.openalex.org"


async def search_papers(
    query: str, *, max_results: int = 10
) -> list[dict]:
    """Search OpenAlex for scientific papers related to a query.

    Returns a list of dicts with: title, authors, year, doi, abstract, citations_count, relevance_score.
    """
    params: dict = {
        "search": query,
        "per_page": max_results,
        "sort": "relevance_score:desc",
        "select": "id,title,authorships,publication_year,doi,abstract_inverted_index,cited_by_count,relevance_score",
    }
    if settings.openalex_email:
        params["mailto"] = settings.openalex_email

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{OPENALEX_BASE}/works", params=params)
        resp.raise_for_status()

    data = resp.json()
    results = []
    for work in data.get("results", []):
        abstract = _reconstruct_abstract(work.get("abstract_inverted_index"))
        authors = [
            a.get("author", {}).get("display_name", "")
            for a in work.get("authorships", [])[:5]
        ]
        results.append({
            "title": work.get("title", ""),
            "authors": authors,
            "year": work.get("publication_year"),
            "doi": work.get("doi"),
            "abstract": abstract,
            "citations_count": work.get("cited_by_count", 0),
            "relevance_score": work.get("relevance_score"),
        })

    return results


def _reconstruct_abstract(inverted_index: dict | None) -> str:
    """Reconstruct abstract text from OpenAlex inverted index format."""
    if not inverted_index:
        return ""
    word_positions: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        for pos in positions:
            word_positions.append((pos, word))
    word_positions.sort(key=lambda x: x[0])
    return " ".join(w for _, w in word_positions)


def compute_literature_score(papers: list[dict]) -> dict:
    """Compute a confidence score (0-100) based on scientific literature evidence.

    Factors:
    - Paper count: more papers = more evidence
    - Citation weight: highly cited papers = stronger evidence
    - Recency: recent papers = more relevant
    - Relevance: OpenAlex relevance scores
    """
    if not papers:
        return {"score": 0, "paper_count": 0, "details": "No scientific literature found."}

    current_year = 2026
    paper_count = len(papers)

    # Factor 1: Paper count (0-25 pts). 10+ papers = max score
    count_score = min(paper_count / 10, 1.0) * 25

    # Factor 2: Citation strength (0-30 pts). Log scale for citations
    citations = [p.get("citations_count", 0) for p in papers]
    total_citations = sum(citations)
    max_citations = max(citations) if citations else 0
    # 1000+ total citations = max score
    citation_score = min(total_citations / 1000, 1.0) * 20
    # Bonus for highly-cited individual papers (100+ citations)
    high_impact_count = sum(1 for c in citations if c >= 100)
    citation_score += min(high_impact_count / 3, 1.0) * 10

    # Factor 3: Recency (0-25 pts). Papers from last 5 years score highest
    years = [p.get("year") or 2000 for p in papers]
    recency_scores = [max(0, 1.0 - (current_year - y) / 20) for y in years]
    recency_score = (sum(recency_scores) / len(recency_scores)) * 25

    # Factor 4: Relevance (0-20 pts). Based on OpenAlex relevance scores
    relevance_vals = [p.get("relevance_score") or 0 for p in papers]
    avg_relevance = sum(relevance_vals) / len(relevance_vals) if relevance_vals else 0
    # OpenAlex relevance is typically 0-200+; normalize
    relevance_score = min(avg_relevance / 150, 1.0) * 20

    total = round(count_score + citation_score + recency_score + relevance_score, 1)

    return {
        "score": min(total, 100),
        "paper_count": paper_count,
        "total_citations": total_citations,
        "max_single_citations": max_citations,
        "high_impact_papers": high_impact_count,
        "avg_year": round(sum(years) / len(years)),
        "details": _score_label(total),
    }


def _score_label(score: float) -> str:
    if score >= 75:
        return "Strong scientific evidence. Multiple well-cited, recent publications support this approach."
    elif score >= 50:
        return "Moderate scientific evidence. Some relevant publications found, but more research may be needed."
    elif score >= 25:
        return "Limited scientific evidence. Few publications found; approach may be novel or underexplored."
    else:
        return "Minimal scientific evidence. This approach lacks published support and carries high uncertainty."


async def get_related_concepts(query: str, *, max_results: int = 5) -> list[dict]:
    """Search OpenAlex for related scientific concepts/topics."""
    params: dict = {
        "search": query,
        "per_page": max_results,
    }
    if settings.openalex_email:
        params["mailto"] = settings.openalex_email

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{OPENALEX_BASE}/concepts", params=params)
        resp.raise_for_status()

    data = resp.json()
    return [
        {
            "name": c.get("display_name", ""),
            "description": c.get("description", ""),
            "works_count": c.get("works_count", 0),
        }
        for c in data.get("results", [])
    ]
