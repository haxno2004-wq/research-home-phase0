"""DOAJ adapter — official API v4 (doaj.org/api).

Terms verified 2026-11-16 (doaj.org/terms): journal-level metadata carries a
CC0 waiver (article metadata likewise); reuse is free and attribution is not
required — we still display source + retrieval date per Researca policy. The
DOAJ name/look-and-feel must not be reproduced; we only show factual
metadata with a link. No key needed for search. Response shapes verified
live on 2026-11-17 (search/journals endpoint).
"""
import urllib.parse

from research_hub.sources import base

API = "https://doaj.org/api"


def _norm_journal(j: dict, doaj_id: str = "") -> dict:
    """Normalize a DOAJ journal bibjson object (shape verified 2026-11-17)."""
    pub = j.get("publisher")
    if isinstance(pub, dict):
        pub = pub.get("name") or ""
    licenses = j.get("license") or []
    lic = ""
    if licenses and isinstance(licenses[0], dict):
        lic = licenses[0].get("type") or licenses[0].get("title") or ""
    keywords = [k for k in (j.get("keywords") or []) if isinstance(k, str)]
    subjects = [s.get("term") for s in (j.get("subject") or [])
                if isinstance(s, dict) and s.get("term")]
    apc = j.get("apc")
    apc_flag = bool(apc.get("has_apc")) if isinstance(apc, dict) else bool(apc)
    review = ""
    rp = (j.get("editorial") or {}).get("review_process")
    if isinstance(rp, list) and rp:
        review = ", ".join(str(x) for x in rp)
    ref = j.get("ref") or {}
    issn = j.get("pissn") or ""
    eissn = j.get("eissn") or ""
    return {
        "in_doaj": True,
        "doaj_id": doaj_id,
        "title": j.get("title") or "",
        "publisher": pub,
        "license": lic,
        "apc": apc_flag,
        "issn": issn,
        "eissn": eissn,
        "keywords": keywords,
        "subjects": subjects,
        "review_process": review,
        "aims_scope_url": ref.get("aims_scope") or "",
        "homepage_url": ref.get("journal") or "",
        "publication_time_weeks": j.get("publication_time_weeks"),
        "url": (f"https://doaj.org/toc/{issn or eissn}"
                if (issn or eissn) else ""),
    }


def journal_by_issn(issn: str):
    """Search DOAJ for a journal by ISSN. Returns None when not listed."""
    issn = (issn or "").strip()
    if not issn:
        return None
    data = base.get_json(f"{API}/search/journals/issn:{issn}", not_found_ok=True)
    results = (data or {}).get("results", [])
    if not results:
        return None
    j = (results[0] or {}).get("bibjson", {})
    return _norm_journal(j, (results[0] or {}).get("id") or "")


def search_journals(query: str, limit: int = 10):
    """Search DOAJ journals by free-text query (CC0 metadata, no key).

    Returns normalized journals in DOAJ's relevance order; empty list when
    nothing matches. A SourceError means the provider could not be reached.
    """
    q = (query or "").strip()
    if not q:
        return []
    data = base.get_json(
        f"{API}/search/journals/{urllib.parse.quote(q)}",
        params={"pageSize": min(limit, 25)})
    out = []
    for r in (data or {}).get("results", [])[:limit]:
        out.append(_norm_journal((r or {}).get("bibjson") or {},
                                 (r or {}).get("id") or ""))
    return out
