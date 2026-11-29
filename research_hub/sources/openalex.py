"""OpenAlex adapter — official REST API (api.openalex.org).

Terms verified 2026-11-16 (help.openalex.org / developers.openalex.org):
data is CC0; casual API use is free — singleton lookups by DOI cost nothing,
list/filter calls draw from a small free daily budget (usage-based freemium
model introduced 2026; keyless ~$0.10/day shared per IP, ~$0.001 per sources
search as measured live 2026-11-17). Keyless: 10 req/s. We use singleton
lookups plus one small list call per verification/recommendation run, far
below limits, and cache results in the local database. An optional free API
key (raises the budget to ~$1/day) is read from the OPENALEX_API_KEY
environment variable — see DATA_SOURCES.md; we never register one
automatically.
"""
import os

from research_hub.sources import base

API = "https://api.openalex.org"
MAILTO = base.CONTACT_EMAIL

_SELECT_WORK = ("id,doi,title,publication_year,authorships,primary_location,"
                "type,cited_by_count,referenced_works,open_access")
_SELECT_REF = "id,doi,title,publication_year,authorships,primary_location"
_SELECT_CITING = "id,doi,title,publication_year,authorships,primary_location,type"
_SELECT_SOURCE = ("id,display_name,issn_l,homepage_url,host_organization_name,"
                  "works_count,cited_by_count,summary_stats,is_in_doaj,type")


def _params(extra=None):
    params = {"mailto": MAILTO}
    key = (os.environ.get("OPENALEX_API_KEY") or "").strip()
    if key:
        params["api_key"] = key
    if extra:
        params.update(extra)
    return params


def fetch_work_by_doi(doi: str):
    """Return normalized work metadata, or None when not indexed."""
    doi = base.clean_doi(doi)
    if not doi:
        return None
    data = base.get_json(f"{API}/works/doi:{doi}",
                         params=_params({"select": _SELECT_WORK}),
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
        params=_params({"filter": "openalex_id:" + "|".join(raw),
                        "select": _SELECT_REF,
                        "per-page": min(len(raw), 50)}))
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


def fetch_citing_works(oa_id: str, limit: int = 25):
    """Return works that cite one OpenAlex work.

    ONE list call per invocation. The provider's `meta.count` is returned
    separately from the capped result list so the UI can say "showing 25 of N"
    instead of implying that the returned page is the complete citation set.
    """
    oid = (oa_id or "").rstrip("/").rsplit("/", 1)[-1].strip()
    if not oid:
        return {"results": [], "total": None}
    data = base.get_json(f"{API}/works", params=_params({
        "filter": f"cites:{oid}",
        "select": _SELECT_CITING,
        "per-page": max(1, min(int(limit or 25), 25)),
    }))
    out = []
    for w in (data or {}).get("results", [])[:limit]:
        n = _normalize_work(w)
        if n["title"] or n["doi"]:
            n["external_id"] = n.get("oa_id", "")
            out.append(n)
    total = ((data or {}).get("meta") or {}).get("count")
    return {"results": out, "total": total}


def search_sources(query: str, limit: int = 10):
    """Search journal/conference sources by free-text query.

    ONE list call per invocation (~$0.001 of the free daily budget as
    measured live 2026-11-17) — acceptable for single-user interactive use;
    cached by the caller in the local database. Returns normalized sources
    in OpenAlex relevance order; empty list when nothing matches.
    """
    q = (query or "").strip()
    if not q:
        return []
    data = base.get_json(f"{API}/sources", params=_params({
        "search": q, "select": _SELECT_SOURCE, "per-page": min(limit, 25)}))
    return [_normalize_source(s) for s in (data or {}).get("results", [])[:limit]]


def _normalize_source(s: dict) -> dict:
    ss = s.get("summary_stats") or {}
    return {
        "oa_id": s.get("id", ""),
        "title": s.get("display_name") or "",
        "issn": s.get("issn_l") or "",
        "homepage": s.get("homepage_url") or "",
        "publisher": s.get("host_organization_name") or "",
        "works_count": s.get("works_count"),
        "cited_by_count": s.get("cited_by_count"),
        "h_index": ss.get("h_index"),
        "mean_citedness_2yr": ss.get("2yr_mean_citedness"),
        "is_in_doaj": bool(s.get("is_in_doaj")),
        "type": s.get("type") or "",
    }


_SELECT_WORK_SEARCH = ("id,doi,title,publication_year,authorships,primary_location,"
                       "type,cited_by_count,open_access,abstract_inverted_index")


def _abstract_from_index(index):
    """Rebuild plain text from OpenAlex's abstract_inverted_index (CC0)."""
    if not index:
        return ""
    positions = {}
    for word, places in index.items():
        for pos in places or []:
            positions[pos] = word
    return " ".join(positions[k] for k in sorted(positions))


def search_works(query: str, limit: int = 10):
    """Search works by free text. ONE list call per invocation (cached by
    the caller). OpenAlex metadata — including reconstructed abstracts —
    is published under CC0; the source and retrieval date are stored with
    every saved record."""
    q = (query or "").strip()
    if not q:
        return []
    data = base.get_json(f"{API}/works", params=_params({
        "search": q, "select": _SELECT_WORK_SEARCH,
        "per-page": min(limit, 25)}))
    out = []
    for w in (data or {}).get("results", [])[:limit]:
        n = _normalize_work(w)
        n["abstract"] = _abstract_from_index(w.get("abstract_inverted_index"))
        n["external_id"] = n.get("oa_id", "")
        if n["title"] or n["doi"]:
            out.append(n)
    return out


_SELECT_FEED = ("id,doi,title,publication_date,publication_year,authorships,"
                "primary_location,type,cited_by_count,open_access,"
                "abstract_inverted_index,is_retracted")


def author_details(authorships):
    """Stable OpenAlex author IDs, ORCID and first institution per author."""
    out = []
    for a in authorships or []:
        auth = a.get("author") or {}
        orcid = (auth.get("orcid") or "").strip()
        if orcid.lower().startswith("https://orcid.org/"):
            orcid = orcid[len("https://orcid.org/"):]
        institution = ""
        for inst in a.get("institutions") or []:
            if inst.get("display_name"):
                institution = inst["display_name"]
                break
        out.append({
            "openalex_id": auth.get("id") or "",
            "name": auth.get("display_name") or a.get("raw_author_name") or "",
            "orcid": orcid,
            "institution": institution,
        })
    return out


def _normalize_feed_work(w: dict) -> dict:
    n = _normalize_work(w)
    details = author_details(w.get("authorships"))
    names = [d["name"] for d in details if d["name"]]
    doi = n.get("doi") or ""
    n.update({
        "authors": ", ".join(names[:6]) + (" et al." if len(names) > 6 else ""),
        "publication_date": (w.get("publication_date") or "")[:10],
        "abstract": _abstract_from_index(w.get("abstract_inverted_index"))[:6000],
        "author_details": details,
        "is_retracted": bool(w.get("is_retracted")),
        "url": (f"https://doi.org/{doi}" if doi
                else (n.get("oa_url") or n.get("oa_id") or "")),
        "external_id": n.get("oa_id", ""),
    })
    return n


def recent_works(search="", from_date="", to_date="", author_ids=None,
                 limit=20, types="article|review", newest_first=True):
    """Fetch recent works for the Research Home feed.

    ONE list call per invocation. Only metadata is fetched (CC0). When
    `search` is supplied, OpenAlex relevance ranking is used; otherwise
    results are newest-first. Provider data can contain future-dated or
    non-article records — the caller validates dates and types.
    """
    parts = []
    if from_date:
        parts.append(f"from_publication_date:{from_date}")
    if to_date:
        parts.append(f"to_publication_date:{to_date}")
    if types:
        parts.append(f"type:{types}")
    parts.append("is_retracted:false")
    ids = [i for i in (author_ids or []) if i][:20]
    if ids:
        parts.append("authorships.author.id:" + "|".join(ids))
    q = (search or "").strip()
    if q:
        parts.append("title_and_abstract.search:" + q)
    params = {
        "filter": ",".join(parts),
        "select": _SELECT_FEED,
        "per-page": max(1, min(int(limit or 20), 25)),
    }
    if newest_first and not q:
        params["sort"] = "publication_date:desc"
    data = base.get_json(f"{API}/works", params=_params(params))
    out = []
    for w in (data or {}).get("results", [])[:limit]:
        item = _normalize_feed_work(w)
        if item["title"] or item["doi"]:
            out.append(item)
    return out

