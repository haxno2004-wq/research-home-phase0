# DATA_SOURCES — Academic Data Source Registry

**Status: NO external integration is active yet.** Nothing is fetched from any
provider by the current build. This registry is prepared for Phase 3 so every
future adapter is added with documented permission.

## Registry

| Provider | Website | API docs | Auth | Licence/ToS highlights | Commercial use | Attribution | Rate limits | Integration method | Status |
|---|---|---|---|---|---|---|---|---|---|
| Crossref | crossref.org | api.crossref.org/workrooms | none (polite pool w/ mailto) | Metadata per publisher CC variants; redistribution rules vary | Generally OK for metadata; check per-record licence | REQUIRED: DOI & "Powered by Crossref" per their policy | polite pool ~50 req/s w/ mailto | REST, JSON | Planned P3 — **to verify before use** |
| OpenAlex | openalex.org | docs.openalex.org | none (optional key for pool) | CC0 (metadata) | Yes | Requested: cite OpenAlex; snapshot option | 100k/day soft, 10 rps | REST, JSON | Planned P3 — **to verify before use** |
| Semantic Scholar | semanticscholar.org | api.semanticscholar.org/api-docs/ | free key for higher tiers | Metadata API; no bulk redistribution w/o agreement | Limited — review terms | Cite S2 + data release | 1 rps unauth / higher w/ key | REST, JSON | Planned P3 — **to verify before use** |
| DOAJ | doaj.org | doaj.org/api | none | ODbL for data | OK w/ attribution | REQUIRED: ODbL attribution | 5 rps advised | REST, JSON | Planned P3 |
| ORCID | orcid.org | info.orcid.org/api | OAuth (member/public API) | Records under CC0 (public); user privacy rules | Yes for public data | ORCID iD display | 12.5 rps (public) | REST, OAuth | Planned P3+ (user-consented) |
| ROR | ror.org | api.ror.org/ | none | CC-BY | Yes w/ attribution | REQUIRED: CC-BY attribution | modest, self-host dump available | REST, JSON | Planned P3 |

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

## Planned adapter architecture (Phase 3)

```
research_hub/sources/
  registry.json     # the table above, machine-readable + last_sync + verification
  base.py           # SourceAdapter: fetch, normalise, attribute, rate-limit, cache
  crossref.py  openalex.py  doaj.py  ...   # independent, add/remove freely
```

Failures are always surfaced as "Data unavailable — source verification required",
never filled with invented values.
