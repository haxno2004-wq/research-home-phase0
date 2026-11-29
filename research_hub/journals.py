"""Journal recommendation engine (Phase 3 part 2).

Honest by construction:
- salient terms are extracted locally (textproc — no AI, no external call);
- candidates come from DOAJ (CC0) and OpenAlex (CC0) searches;
- scoring is a plain keyword-overlap estimate against each journal's indexed
  scope fields — clearly labelled in the UI as an estimate, never an
  acceptance prediction;
- metrics (works count, citations, h-index) are real, source-labelled values;
- only the derived term list is transmitted in queries — never the full
  manuscript text and never uploaded documents.
"""
from datetime import datetime, timezone

from research_hub import textproc
from research_hub.sources import base as source_base
from research_hub.sources import doaj, openalex


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def build_terms(paper: dict, extra_text: str = "") -> list:
    """Salient terms from title (weighted ×2), abstract, keywords and any
    user-provided extra text."""
    title = paper.get("title") or ""
    parts = [title, title, paper.get("abstract") or "",
             paper.get("keywords") or "", extra_text or ""]
    return textproc.salient_terms(" ".join(parts), limit=10)


def build_queries(paper: dict, extra_text: str = "") -> list:
    """Provider search phrases. Both DOAJ and OpenAlex use AND semantics,
    so long term lists match nothing; the paper's two most frequent
    two-word phrases ("deep learning", "protein structure") are precise
    and cost at most two calls per provider."""
    title = paper.get("title") or ""
    text = " ".join([title, title, paper.get("abstract") or "",
                     paper.get("keywords") or "", extra_text or ""])
    phrases = textproc.bigrams(text, limit=2)
    if not phrases:
        terms = textproc.salient_terms(text, limit=2)
        if len(terms) == 2:
            phrases = [" ".join(terms)]
    return phrases


def _reference(terms: list) -> list:
    return terms[:8]


def _merge_and_sort(candidates: list) -> list:
    """Deduplicate by ISSN (or title) and merge DOAJ facts with OpenAlex
    metrics; sort by overlap score, then search rank."""
    def key(c):
        issn = (c.get("issn") or "").lower()
        return "i:" + issn if issn else "t:" + (c.get("title") or "").lower()

    merged, order = {}, []
    for c in candidates:
        k = key(c)
        if k in merged:
            m = merged[k]
            if {m["source"], c["source"]} == {"doaj", "openalex"}:
                m["source"] = "doaj+openalex"
            for f, v in c.items():
                if v not in (None, "") and m.get(f) in (None, ""):
                    m[f] = v
            m["score_pct"] = max(m.get("score_pct") or 0, c.get("score_pct") or 0)
            for t in c.get("matched_terms") or []:
                if t not in m["matched_terms"]:
                    m["matched_terms"].append(t)
        else:
            merged[k] = dict(c)
            order.append(k)
    out = [merged[k] for k in order]
    out.sort(key=lambda c: (-(c.get("score_pct") or 0),
                            (c.get("title") or "").lower()))
    return out


def recommend(paper: dict, extra_text: str = "") -> dict:
    """Search DOAJ + OpenAlex for candidate journals and score them against
    the paper's salient terms. Provider failures are recorded honestly in
    `errors` — candidates from the remaining source are still returned."""
    terms = build_terms(paper, extra_text)
    queries = build_queries(paper, extra_text)
    if not terms or not queries:
        raise ValueError(
            "Add an abstract or keywords to this paper first — "
            "recommendations analyse their text (a title of common words "
            "is not enough).")
    reference = _reference(terms)
    result = {"terms": terms, "queries": queries, "reference_terms": reference,
              "retrieved_at": None, "candidates": [], "errors": {}}
    now = _now()

    # ---- DOAJ (journal metadata under CC0; search needs no key) ----
    try:
        seen = set()
        for q in queries:
            for j in doaj.search_journals(q, limit=6):
                if j.get("title", "").lower() in seen:
                    continue
                seen.add(j.get("title", "").lower())
                hay = " ".join([j.get("title") or "", j.get("publisher") or ""]
                               + (j.get("keywords") or [])
                               + (j.get("subjects") or [])).lower()
                matched = [t for t in reference if t in hay]
                result["candidates"].append({
                    "source": "doaj", "found_by": q, "type": "journal",
                    "title": j.get("title", ""), "publisher": j.get("publisher", ""),
                    "issn": j.get("issn", ""), "eissn": j.get("eissn", ""),
                    "license": j.get("license", ""), "apc": j.get("apc", False),
                    "review_process": j.get("review_process", ""),
                    "publication_time_weeks": j.get("publication_time_weeks"),
                    "url": j.get("url", ""), "aims_scope_url": j.get("aims_scope_url", ""),
                    "is_in_doaj": True,
                    "matched_terms": matched,
                    "score_pct": int(round(100 * len(matched) / max(1, len(reference)))),
                    "retrieved_at": now,
                })
        result["retrieved_at"] = now
    except source_base.SourceError as exc:
        result["errors"]["doaj"] = str(exc)

    # ---- OpenAlex (CC0; two sources-search calls, ~$0.002 budget) ----
    try:
        seen = set()
        for q in queries:
            for s in openalex.search_sources(q, limit=6):
                key = s.get("oa_id") or s.get("title", "").lower()
                if key in seen:
                    continue
                seen.add(key)
                hay = " ".join([s.get("title") or "",
                                s.get("publisher") or ""]).lower()
                matched = [t for t in reference if t in hay]
                result["candidates"].append({
                    "source": "openalex", "found_by": q,
                    "type": s.get("type") or "",
                    "title": s.get("title", ""), "publisher": s.get("publisher", ""),
                    "issn": s.get("issn", ""), "homepage": s.get("homepage", ""),
                    "works_count": s.get("works_count"),
                    "cited_by_count": s.get("cited_by_count"),
                    "h_index": s.get("h_index"),
                    "mean_citedness_2yr": s.get("mean_citedness_2yr"),
                    "is_in_doaj": bool(s.get("is_in_doaj")),
                    "matched_terms": matched,
                    "score_pct": int(round(100 * len(matched) / max(1, len(reference)))),
                    "retrieved_at": now,
                })
        result["retrieved_at"] = result["retrieved_at"] or now
    except source_base.SourceError as exc:
        result["errors"]["openalex"] = str(exc)

    result["candidates"] = _merge_and_sort(result["candidates"])
    return result
