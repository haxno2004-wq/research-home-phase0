"""DOAJ adapter — official API v4 (doaj.org/api).

Terms verified 2026-11-16 (doaj.org/terms): journal-level metadata carries a
CC0 waiver (article metadata likewise); reuse is free and attribution is not
required — we still display source + retrieval date per HAXNO policy. The
DOAJ name/look-and-feel must not be reproduced; we only show factual
metadata with a link. No key needed for search.
"""
from research_hub.sources import base

API = "https://doaj.org/api"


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
    licenses = j.get("license") or []
    return {
        "in_doaj": True,
        "title": j.get("title", ""),
        "publisher": j.get("publisher", ""),
        "license": (licenses[0].get("title") if licenses and
                    isinstance(licenses[0], dict) else "") or "",
        "apc": bool(j.get("apc")),
        "url": (results[0].get("id") and
                f"https://doaj.org/toc/{j.get('permalink', '')}") or "",
    }
