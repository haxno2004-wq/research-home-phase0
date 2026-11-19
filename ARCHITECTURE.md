# ARCHITECTURE

## Services (one machine, loopback only)

| Service | Port | Tech | Role |
|---|---|---|---|
| Command Center dashboard | 8501 | stdlib http.server | Module cards, task history, events, metrics |
| Command Center API | 8000 | FastAPI | `/health`, `/providers`, `/projects`, `/runs`, module run, `/ai/generate` |
| **Research Hub** | **8001** | **FastAPI + vanilla JS SPA** | Full research product (flagship) |
| AI router | — | stdlib urllib | Ollama (optional) → Gemini → Groq → OpenRouter; no paid fallback |

## Research Hub structure

```
research_hub/
  app.py        FastAPI app: UI shell + /api/* JSON endpoints (session-protected);
                shell injects mtime-based asset versions (cache-busting)
  auth.py       scrypt password hashing, opaque sessions, username-or-email login
                (Phase 2/4a)
  db.py         research domain storage (separate SQLite file)
  documents.py  document library domain layer + version history (Phase 2)
  storage.py    validated file storage outside web root (Phase 2)
  textproc.py   local lexical analysis: term + bigram ranking (stdlib, no AI)
  journals.py   journal recommendation engine (search -> merge -> score)
  sources/      verified data-source adapters (Phase 3): base.py (SourceError,
                DOI cleaning, honest identification), crossref.py, openalex.py,
                doaj.py — independent modules, one contract
  static/
    index.html  SPA shell (merged sidebar nav, topbar, hash router, auth screen)
    style.css   scholarly design system (warm paper, serif headings, light/dark,
                responsive, print rules)
    app.js      merged Papers & Submissions workspace, Literature & Integrity
                shell, forms, kanban, timeline, portfolio, verification,
                journal finder, toasts
data/research_hub.db   papers, paper_events, users, sessions, documents,
                       document_versions, paper_sources, paper_references,
                       journal_recommendations (isolation from hub tables)
data/documents/        uploaded files (NOT web-served; authenticated downloads only)
```

### Data model (research_hub.db)
- `papers` — title, authors, year, venue, doi, status (16-stage lifecycle), journal_name,
  manuscript_id, submission/revision/decision/publication dates, notes, abstract,
  keywords, `is_demo` flag.
- `paper_events` — append-only history: created / status_change (from→to) / update;
  timestamp + actor on every row (actor = authenticated username since Phase 2).
- `users` — username, scrypt password hash, profile fields; single admin until Phase 7.
- `sessions` — SHA-256 token digests, expiry, revocation; raw tokens never stored.
- `documents` — owner (user_id), optional paper link, folder/type/tags, current
  version, size, sha256, is_demo flag.
- `document_versions` — immutable per-version records (storage file, size, sha256,
  note, recorded by/at).
- `paper_sources` — one row per provider result (crossref/openalex/doaj): payload,
  DOI/ISSN queried, retrieval date; a re-verify replaces the previous row for that
  source (Phase 3).
- `paper_references` — indexed reference list per paper (position, title, authors,
  year, doi, venue, OpenAlex id, source + retrieval date; Phase 3).
- `journal_recommendations` — one stored recommendation run per paper (terms,
  full payload with candidates/filters provenance, retrieval date; replaced on
  re-run, cascades with the paper; Phase 3).

### Design rules
1. **Stdlib-first core** (Windows Smart App Control blocks numpy's DLL): only
   pure-Python dependencies (fastapi, uvicorn, apscheduler, pytest, httpx-for-tests).
2. **No fabricated data**: UI renders only API-stored facts; future-phase modules are
   explicit placeholders; demo data is flagged and isolated.
3. **Hub integration**: research metrics/events reach the Command Center through the
   module agent (`modules/research_saas/agent.py`); Command Center links to :8001.
4. **Loopback-only**; session authentication required for all API endpoints
   (Phase 2): scrypt password hashing, opaque hashed session tokens, HttpOnly +
   SameSite=Lax cookie, 7-day expiry. Secure flag + TLS at deployment (Phase 9).
5. **Uploaded files** are validated (extension whitelist + magic-byte sniffing +
   25 MB cap), stored under `data/documents/` outside any web-served directory,
   and reachable only via authenticated download endpoints.

## Future-proofing (already in place)
- Multi-tenant: `is_demo` pattern shows row-level flags; Phase 7 adds tenant/user
  columns + RBAC without schema redesign (papers/events are the core entities).
- Journal integrations (Phase 3): live in `research_hub/sources/` as independent
  adapters with per-source terms in DATA_SOURCES.md (Crossref/OpenAlex/DOAJ
  active; add/remove freely).
- Publication/partner tiers: journal records will carry a `verification_level`
  (listed / verified / integrated / partner) — see Section 7 of the master prompt.
