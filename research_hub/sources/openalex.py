"""OpenAlex adapter — official REST API (api.openalex.org).

Terms verified 2026-11-16 (help.openalex.org / developers.openalex.org):
data is CC0; casual API use is free — singleton lookups by DOI cost nothing,
list/filter calls draw from a small free daily budget (usage-based freemium
model introduced 2026). Keyless: 10 req/s. We use singleton lookups and one
small batched list call per verification, far below limits, and cache
results in the local database. A free API key is planned before any scaled
use (see DATA_SOURCES.md).
"""
from research_hub.sources import base

API = "https://api.openalex.org"
MAILTO = base.CONTACT_EMAIL

_SELECT_WORK = ("id,doi,title,publication_year,authorships,primary_location,"
                "type,cited_by_count,referenced_works,open_access")
_SELECT_REF = "id,doi,title,publication_year,authorships,primary_location"


def fetch_work_by_doi(doi: str):
    """Return normalized work metadata, or None when not indexed."""
    doi = base.clean_doi(doi)
    if not doi:
        return None
    data = base.get_json(f"{API}/works/doi:{doi}",
                         params={"select": _SELECT_WORK, "mailto": MAILTO},
                         not_found_ok=True)
    if not data:
        return None
    return _normalize_work(data)


def _authors_of(work: dict) -> str:
    return ", ".join(
        a["author"]["display_name"]
        for a in work.get("authorships", []) or []
        if (a.get("author") or {}).get("display_name"))


def _normalize_work(w: dict) -> dict:
    src = (w.get("primary_location") or {}).get("source") or {}
    oa = w.get("open_access") or {}
    return {
        "oa_id": w.get("id", ""),
        "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
        "title": w.get("title") or "",
        "authors": _authors_of(w),
        "year": w.get("publication_year"),
        "venue": src.get("display_name") or "",
        "source_issn": src.get("issn_l") or "",
        "source_is_in_doaj": src.get("is_in_doaj"),
        "type": w.get("type") or "",
        "citations_openalex": w.get("cited_by_count"),
        "open_access": bool(oa.get("is_oa")),
        "oa_url": oa.get("oa_url") or "",
        "referenced_works": w.get("referenced_works") or [],
    }


def fetch_referenced_works(oa_ids, limit=25):
    """Fetch details for a work's referenced_works (OpenAlex IDs).

    Returns references in the order they appear in the source record. Some
    cited works may not be indexed — those are reported by position in the
    UI as "not indexed", never skipped silently in the count.
    """
    raw = [i.rsplit("/", 1)[-1] for i in (oa_ids or [])[:limit]]
    if not raw:
        return []
    data = base.get_json(
        f"{API}/works",
        params={"filter": "openalex_id:" + "|".join(raw),
                "select": _SELECT_REF, "per-page": min(len(raw), 50),
                "mailto": MAILTO})
    by_id = {w.get("id", "").rsplit("/", 1)[-1]: w
             for w in (data or {}).get("results", [])}
    out = []
    for position, oid in enumerate(raw, start=1):
        w = by_id.get(oid)
        if not w:
            out.append({"position": position, "title": "Not indexed in OpenAlex",
                        "authors": "", "year": None, "doi": "", "venue": "",
                        "oa_id": ""})
            continue
        src = (w.get("primary_location") or {}).get("source") or {}
        out.append({
            "position": position,
            "title": w.get("title") or "Title unavailable in source",
            "authors": _authors_of(w),
            "year": w.get("publication_year"),
            "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
            "venue": src.get("display_name") or "",
            "oa_id": w.get("id", ""),
        })
    return out
