"""Crossref adapter — official REST API (api.crossref.org).

Terms verified 2026-11-16 (crossref.org/documentation): no signup; metadata
is open and may be used for any purpose (abstracts may carry publisher
copyright — we never fetch abstracts from Crossref); polite pool expects a
mailto contact + identifying User-Agent; limits (polite pool) 10 req/s
single-record, 3 req/s for lists, concurrency 3. We stay far below and cache
results in the local database.
"""
from research_hub.sources import base

API = "https://api.crossref.org"


def fetch_work_by_doi(doi: str):
    """Return normalized work metadata, or None when the DOI is unknown."""
    doi = base.clean_doi(doi)
    if not doi:
        return None
    data = base.get_json(f"{API}/works/{doi}", params={"mailto": base.CONTACT_EMAIL},
                         not_found_ok=True)
    if not data:
        return None
    return _normalize(data.get("message", {}))


def _normalize(msg: dict) -> dict:
    dates = (msg.get("published") or {}).get("date-parts") or [[None]]
    year = dates[0][0] if dates and dates[0] else None
    authors = ", ".join(
        " ".join(part for part in (a.get("given"), a.get("family")) if part)
        for a in msg.get("author", []))
    return {
        "doi": msg.get("DOI", ""),
        "title": (msg.get("title") or [""])[0],
        "authors": authors,
        "year": year,
        "venue": (msg.get("container-title") or [""])[0],
        "type": msg.get("type", ""),
        "publisher": msg.get("publisher", ""),
        "issn": ", ".join(msg.get("ISSN", [])[:2]),
        "url": msg.get("URL", ""),
        "citations_crossref": msg.get("is-referenced-by-count"),
        "references_count": msg.get("references-count"),
    }


def search_works(query: str, limit: int = 10):
    """Search works by bibliographic query. ONE list call, cached by callers.

    Provider terms: list calls stay in the polite pool (mailto supplied);
    abstracts are deliberately not requested (publisher copyright).
    """
    q = (query or "").strip()
    if not q:
        return []
    data = base.get_json(
        f"{API}/works",
        params={"query.bibliographic": q, "rows": min(limit, 20),
                "select": "DOI,title,author,issued,container-title,URL,type,"
                          "is-referenced-by-count",
                "mailto": base.CONTACT_EMAIL})
    out = []
    for item in (data or {}).get("message", {}).get("items", [])[:limit]:
        n = _normalize(item)
        if n["title"] or n["doi"]:
            out.append(n)
    return out

