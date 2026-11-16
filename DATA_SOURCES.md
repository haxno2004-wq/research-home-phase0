# DATA_SOURCES — Academic Data Source Registry

**Status (2026-11-16): Crossref, OpenAlex and DOAJ are ACTIVE via
`research_hub/sources/`.** Every lookup sends only a DOI or ISSN — never an
uploaded manuscript. Results are cached in the local database with the source
name and retrieval date. Semantic Scholar / ORCID / ROR remain **planned and
unintegrated** — their terms must be re-verified before first use.

## Registry

| Provider | Website | API docs | Auth | Licence/ToS highlights | Commercial use | Attribution | Rate limits | Integration method | Status |
|---|---|---|---|---|---|---|---|---|---|
| Crossref | crossref.org | crossref.org/documentation/retrieve-metadata/rest-api | none (polite pool w/ mailto) | Metadata open, reuse generally free; abstracts may carry publisher copyright — **we never take abstracts from Crossref** | OK for metadata; check per-record licence | Polite pool: identifying UA + mailto contact | Verified 2026-11-16: polite ~10 req/s single-record, ~3 req/s lists | REST, JSON | **ACTIVE** (`sources/crossref.py`, DOI work lookup) |
| OpenAlex | openalex.org | help.openalex.org/api | none (keyless); free API key planned | **CC0**; 2026 pricing: usage-based freemium — singleton DOI lookups free, list/filter calls draw from a small free daily budget (keyless ~$0.10/day; free key ×10) | Yes (budget applies) | Requested: cite OpenAlex; snapshot option | Verified 2026-11-16: keyless 10 req/s | REST, JSON | **ACTIVE** (`sources/openalex.py`, work lookup + referenced works) |
| DOAJ | doaj.org | doaj.org/api | none | Journal-level metadata under **CC0 waiver**; DOAJ name/look-and-feel must not be reproduced — factual metadata + link only | Yes | Not required (we still label source + date) | Verified 2026-11-16: no key needed for search; keep well below limits | REST, JSON (API v4) | **ACTIVE** (`sources/doaj.py`, journal-by-ISSN check) |
| Semantic Scholar | semanticscholar.org | api.semanticscholar.org/api-docs/ | free key for higher tiers | Metadata API; no bulk redistribution w/o agreement | Limited — review terms | Cite S2 + data release | 1 rps unauth / higher w/ key | REST, JSON | Planned — **to verify before use** |
| ORCID | orcid.org | info.orcid.org/api | OAuth (member/public API) | Public records CC0; user privacy rules | Yes for public data | ORCID iD display | 12.5 rps (public) | REST, OAuth | Planned P3+ (user-consented) |
| ROR | ror.org | api.ror.org/ | none | CC-BY | Yes w/ attribution | REQUIRED: CC-BY attribution | modest, self-host dump available | REST, JSON | Planned P3 |

Terms were re-checked via the providers' official pages on **2026-11-16**
(Crossref "Access and authentication"; OpenAlex "Authentication" + "Pricing"
(2026-11-03 revision); DOAJ "Terms and conditions"). Re-verify before any
scaled, commercial or redistributed use — especially OpenAlex pricing.

## Standing rules for every adapter (non-negotiable)

1. Check the provider's current terms **before** first call; record retrieval date
   + licence on every stored field.
2. Never scrape HTML when an API exists; never bypass auth or paywalls.
3. Respect rate limits; cache responses; identify our client (polite UA/mailto).
4. Store bibliographic **metadata + official links** — not full-text copies —
   unless the source licence explicitly permits storage/redistribution.
5. Every displayed metric carries: source name, retrieval date, verification status.
6. Provide correction/removal procedure for any organisation whose data we list.
7. A source that cannot grant our use case is **not integrated** — no exceptions.
8. Only DOI/ISSN identifiers are transmitted for verification. Uploaded
   manuscripts and documents **never leave the machine** (see
   SECURITY_AND_COMPLIANCE.md).

## Adapter architecture (Phase 3, in use)

```
research_hub/sources/
  base.py       # honest identification (UA + mailto), SourceError, DOI cleaning
  crossref.py   # work-by-DOI → normalized metadata (no abstracts, per policy)
  openalex.py   # work-by-DOI + referenced-works list (batched, top 25)
  doaj.py       # journal-by-ISSN (CC0 metadata)
```

What verification stores (per paper): one row per source in `paper_sources`
(payload + retrieval date; a re-verify replaces the previous row), plus the
indexed reference list in `paper_references`. Not every cited work is indexed
by OpenAlex — absent entries are labelled "not indexed", never skipped
silently or invented.
