# DATA_SOURCES — Academic Data Source Registry

**Status (2026-11-19): Crossref, OpenAlex and DOAJ are ACTIVE via
`research_hub/sources/`.** Every lookup sends only a DOI, ISSN or a user-typed
search phrase — never an uploaded manuscript or document text. Results are
cached in the local database with the source name and retrieval date.
Semantic Scholar / ORCID / ROR remain **planned and unintegrated** — their
terms must be re-verified before first use.

## Registry

| Provider | Website | API docs | Auth | Licence/ToS highlights | Commercial use | Attribution | Rate limits | Integration method | Status |
|---|---|---|---|---|---|---|---|---|---|
| Crossref | crossref.org | crossref.org/documentation/retrieve-metadata/rest-api | none (polite pool w/ mailto) | Metadata open, reuse generally free; abstracts may carry publisher copyright — **we never take abstracts from Crossref** | OK for metadata; check per-record licence | Polite pool: identifying UA + mailto contact | Verified 2026-11-16: polite ~10 req/s single-record, ~3 req/s lists | REST, JSON | **ACTIVE** (`sources/crossref.py`: DOI work lookup + bibliographic works search) |
| OpenAlex | openalex.org | help.openalex.org/api | none (keyless); optional free key via `OPENALEX_API_KEY` env | **CC0**; 2026 pricing: usage-based freemium — singleton DOI lookups free, list/filter calls cost (~$0.001 per sources search, measured live 2026-11-17) | Yes (budget applies) | Requested: cite OpenAlex; snapshot option | Verified 2026-11-16: keyless 10 req/s; keyless budget ~$0.10/day shared per IP, free key ×10 | REST, JSON | **ACTIVE** (`sources/openalex.py`: work lookup, referenced works, source search, **works search + CC0 abstract reconstruction**) |
| DOAJ | doaj.org | doaj.org/api | none | Journal-level metadata under **CC0 waiver**; DOAJ name/look-and-feel must not be reproduced — factual metadata + link only | Yes | Not required (we still label source + date) | Verified 2026-11-16: no key for search; keep well below limits | REST, JSON (API v4) | **ACTIVE** (`sources/doaj.py`: journal-by-ISSN check, **journal search**) |
| Semantic Scholar | semanticscholar.org | api.semanticscholar.org/api-docs/ | free key for higher tiers | Metadata API; no bulk redistribution w/o agreement | Limited — review terms | Cite S2 + data release | 1 rps unauth / higher w/ key | REST, JSON | Planned — **to verify before use** |
| ORCID | orcid.org | info.orcid.org/api | OAuth (member/public API) | Public records CC0; user privacy rules | Yes for public data | ORCID iD display | 12.5 rps (public) | REST, OAuth | Planned P3+ (user-consented) |
| ROR | ror.org | api.ror.org/ | none | CC-BY | Yes w/ attribution | REQUIRED: CC-BY attribution | modest, self-host dump available | REST, JSON | Planned P3 |

Terms were re-checked via the providers' official pages on **2026-11-16**
(Crossref "Access and authentication"; OpenAlex "Authentication" + "Pricing"
(2026-11-03 revision); DOAJ "Terms and conditions"). Live response shapes were
verified on **2026-11-17** (DOAJ journal search, OpenAlex sources search).
Re-verify before any scaled, commercial or redistributed use — especially
OpenAlex pricing.

**Search semantics (measured live 2026-11-17):** both DOAJ and OpenAlex use
**AND** semantics — multi-term queries return only records matching every
term. The recommendation engine therefore queries with the paper's two most
frequent two-word phrases (e.g. "deep learning", "protein structure"), which
yields focused results at ≤2 calls per provider. A recommendation run costs
at most ~$0.002 of the OpenAlex budget.

**Optional OpenAlex key:** set `OPENALEX_API_KEY=<key>` in `.env` (free key at
openalex.org/settings/api) to raise the daily budget ~10×. HAXNO never
registers keys automatically.

**Discover search + budget policy (Phase 4b, v0.8.0):** a Discover query is
sent to Crossref and OpenAlex and the two result sets are merged/deduplicated
by DOI or normalized title. Each provider response is cached in SQLite for
**24 hours** (cache key hashes provider + normalized query + limit), so a
repeated search costs nothing. Live calls are capped at **30 per provider per
user per day**; the UI shows today's usage, and cached results remain
available when the cap is reached. Only the user-typed phrase is transmitted.
OpenAlex abstracts are reconstructed from `abstract_inverted_index` and used
under **CC0**; Crossref abstracts are deliberately not requested because they
may carry publisher copyright. Citation counts are displayed as provider
counts, not independently verified totals.

**Research Home feed + private follows policy (Phase 4c, v0.9.0):** the feed is
built from **OpenAlex only**, because OpenAlex exposes date/type filters and
stable author IDs needed for following; Crossref recent-works probes returned
implausible dates (e.g. year 2203) and no equivalent author identifiers, so
Crossref remains a verification/Discover source. Each feed query is **one list
call**: a broad feed costs ≈ $0.0001, a personalized feed uses at most two
calls (≈ $0.001 each), and Following uses one call for up to 20 followee IDs.
Responses are cached for **6 hours** in `search_cache` (provider
`openalex_feed`); manual refresh has a **15-minute cooldown**; live calls share
the same **30/provider/user/day** cap as Discover.

Every record is validated before display: publication date within the query
window, sane year (1900 → today), `type:article|review`, `is_retracted:false`,
non-empty title, then DOI/title dedupe. Future-dated, retracted, dataset or
paratext records exposed by the provider are dropped and counted
(`filtered_out`) — never shown as "latest". The UI states that "latest" means
**recently published or indexed by the provider**, coverage varies by field and
publisher, and the feed is not exhaustive or real-time. Personalization uses
only the user's own real papers (demo rows excluded) and saved library sources,
reduced locally to at most two two-word phrases; only those phrases (or
followed OpenAlex author IDs) are transmitted. **Google Scholar and
ResearchGate are not scraped** — neither offers a permitted public feed API and
both prohibit crawling. Follows are private local rows (max 20) with no public
profiles, follower counts, likes, comments or posting in the beta; ORCID and
institution on an author chip are OpenAlex metadata, not independently
verified.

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

## Adapter architecture (Phase 3/4b, in use)

```
research_hub/sources/
  base.py       # honest identification (UA + mailto), SourceError, DOI cleaning
  crossref.py   # work-by-DOI + bibliographic works search (no abstracts, per policy)
  openalex.py   # work-by-DOI + references + source search + works search +
                # recent-works feed with date/type/author filters (4c)
  doaj.py       # journal-by-ISSN (CC0 metadata)
```

What verification stores (per paper): one row per source in `paper_sources`
(payload + retrieval date; a re-verify replaces the previous row), plus the
indexed reference list in `paper_references`. Not every cited work is indexed
by OpenAlex — absent entries are labelled "not indexed", never skipped
silently or invented. Discover results the user chooses to keep are copied
into `literature_items` with their provider and retrieval date; the cache in
`search_cache` is disposable and expires.
