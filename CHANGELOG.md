# CHANGELOG

## v0.7.0 — 2026-11-19 — Scholarly UI + merged workspaces (Phase 4a)

### Added
- **Scholarly visual refresh**: warm-paper palette, serif headings, restrained
  deep-teal/brick accents, denser metadata tables, updated brand mark. The
  generic SaaS look is gone; the UI now reads like a research workspace.
- **Split sign-in page**: invite-only framing, research value proposition,
  privacy note, and a single honest form. The form accepts **username or
  email** (case-insensitive email match); no non-working ORCID/institution
  buttons are shown.
- **Merged Papers & Submissions workspace**: one navigation entry and one page
  with tabs for *Manuscripts* and *Submission board*. The data model still
  keeps one paper → many submission attempts.
- **Merged Literature & Integrity section**: tabs for Discover, Library,
  Compare, Originality and Drafts, replacing the separate Literature and
  Similarity placeholders. Phase 4b will fill these with real functionality.
- **ORCID identity badge** on the portfolio; the ORCID iD is still stored as
  entered. Public ORCID profile import is Phase 5.
- **Research-integrity policy** documented and surfaced in the UI: no AI
  humanizer/detector evasion; local-library originality only; authorship/AI-use
  declaration + deterministic writing-quality report instead.

### Changed
- Sign-in error text now says "Incorrect username/email or password".
- Dashboard/portfolio/nav links point at the merged workspaces; old
  `#/submissions` and `#/similarity` hashes remain aliases.
- Settings notes that ORCID profile import arrives in Phase 5.

### Tests
- 60 passing (58 → 60): email-based login and merged shell navigation.
- Live browser smoke: merged Papers/Submissions tabs, Literature & Integrity
  tabs, alias routes, portfolio/documents/journal finder/settings, zero
  console errors. Auth screen visually verified.

### Limitations
- Literature & Integrity tabs are **honest Phase 4b placeholders** — no search
  or similarity results are generated yet.
- ORCID **login** is post-beta; only the identity badge/profile field exists
  now. Import arrives in Phase 5.
- No AI rewriting/humanizer. Originality is local-library only and clearly
  labelled as an estimate, not a plagiarism verdict.

## v0.6.0 — 2026-11-19 — Journal Recommendation Engine (Phase 3, part 2)

### Added
- **Journal Finder** (`#/journals`) — the first real journal-intelligence
  feature: pick a paper, optionally paste extra text, and get candidate
  journals from **DOAJ** and **OpenAlex** with an honest keyword-overlap
  score. Filters: license, APC-free, DOAJ-listed only. Every card shows
  real metadata (publisher, license, APC, review process, publication time,
  ISSN from DOAJ; works count, citations, journal h-index, 2-yr mean
  citedness from OpenAlex) with source + retrieval date.
- **Local lexical analysis** (`research_hub/textproc.py`): deterministic
  term-frequency extraction + two-word phrase (bigram) ranking. No AI, no
  external call — labelled as such in the UI.
- **Recommendation engine** (`research_hub/journals.py`): searches each
  provider with the paper's two most frequent two-word phrases (both APIs
  use AND semantics — long queries match nothing; verified live), merges
  DOAJ facts with OpenAlex metrics by ISSN/title, scores by overlap against
  the top 8 salient terms, and stores one run per paper in
  `journal_recommendations` (replace-on-rerun, cascade delete with paper).
- **API**: `POST /api/papers/{id}/recommend-journals` (optional
  `extra_text`), `GET /api/papers/{id}/recommendations`.
- **Optional OpenAlex API key**: read from the `OPENALEX_API_KEY`
  environment variable (never auto-registered). A run costs at most two
  OpenAlex list calls (~$0.002 of the free daily budget).
- **Cache-busting for static assets**: the shell route injects an
  mtime-derived version into `style.css`/`app.js` URLs and sends
  `Cache-Control: no-cache`, so edits are picked up without manual cache
  clearing.

### Honesty rules implemented
- Scoring is a **keyword-overlap estimate**, not an acceptance prediction —
  stated on the page and on every card. No acceptance rates, quartiles or
  impact factors are shown or invented.
- Provider failures are displayed as "unavailable" with the reason; no
  fallback values. Metric labels say which provider counted them.
- Search queries show exactly what was sent: the two derived phrases.

### Fixed
- DOAJ `journal_by_issn` normalization now matches the live v4 response
  shapes (publisher is an object, license uses `type`, APC uses `has_apc`)
  — verified against the live API on 2026-11-17.

### Tests
- 58 passing (52 → 58): recommendation flow (scoring, merge by ISSN,
  honest empty metrics, sorting, storage + replace-on-rerun, cascade
  delete), 422 when text is unusable, provider-failure handling (both down,
  one down), bigram/term extraction determinism.

### Limitations
- Candidates come from DOAJ (open access) and OpenAlex source search;
  subject classification is lexical only — no semantic embedding, no AI.
- PDF/DOCX text extraction is still Phase 4: the finder analyses the
  paper's title/abstract/keywords plus any text you paste.
- OpenAlex keyless budget (~$0.10/day shared per IP) supports roughly
  30–50 runs/day at ~$0.002 per run; add a free key to raise it 10×.

## v0.5.0 — 2026-11-16 — Verified sources + Researcher Portfolio (Phase 3, part 1)

### Added
- **Data-source adapter framework** (`research_hub/sources/`): shared plumbing
  (`base.py`: honest User-Agent + mailto contact, timeouts, `SourceError`,
  DOI cleaning) plus independent adapters for **Crossref**, **OpenAlex** and
  **DOAJ**. Provider terms verified against official pages on 2026-11-16
  before integration (see DATA_SOURCES.md).
- **Paper verification** (`POST /api/papers/{id}/verify`): sends only the
  paper's DOI to Crossref and OpenAlex; stores the normalized official record
  per source in `paper_sources` with retrieval date; fetches the indexed
  reference list (OpenAlex `referenced_works`, top 25, batched) into
  `paper_references`; checks the venue's ISSN against DOAJ. Failures are
  reported honestly as `unavailable`/`not found` — **no value is ever
  invented**; unindexed references are labelled, not skipped.
- **Researcher Portfolio page** (`#/portfolio`): identity header (name,
  affiliation, email, ORCID link, bio, initials avatar), stat tiles (papers by
  stage), verified-citations tile that shows **"Data unavailable"** (never 0)
  when nothing is verified, publications table with DOI links, recent activity,
  upcoming deadlines, document-library totals, and a Print/PDF button with
  dedicated print stylesheet (chrome hidden, verification labels preserved).
- Papers gained `abstract` + `keywords` fields (additive migration; edit
  modal, detail view chips, portfolio-ready).
- Document-library totals helper `documents.stats_for_user()`.

### Data provenance rules implemented
- Every stored verification record carries source name + retrieval date
  (re-verify replaces the previous record for that source).
- Citations totals are computed **only** from Crossref-verified counts; any
  non-numeric or missing value contributes "unavailable", never a fake sum.
- Only DOI/ISSN identifiers are transmitted; uploaded documents never leave
  the machine.

### Tests
- 52 passing (44 → 52): adapters fully mocked (no network in tests) — verify
  success + provenance storage, re-verify replacement, DOI-less verify → 422,
  honest failure modes (SourceError → `unavailable`, unknown DOI →
  `not_found`), no-rows-recorded assertions, abstract/keywords round-trip,
  portfolio aggregation + citation-sum honesty, `clean_doi` unit test.

### Limitations
- OpenAlex moved to usage-based freemium in 2026: list calls (used for
  referenced works) draw from a small keyless daily budget — a free API key
  is planned before any scaled use (documented decision, DATA_SOURCES.md).
- Reference lists come from OpenAlex indexing only; papers whose references
  are not indexed show a labelled "not indexed" placeholder.
- Journal recommendation engine is Phase 3 part 2 (next).

## v0.4.0 — 2026-11-16 — Authentication + Document Library (Phase 2)

### Added
- **Auth foundation**: first-run setup screen (creates local admin), scrypt
  password hashing (stdlib, salted, constant-time verify), opaque session
  tokens (stored as SHA-256 digests), HttpOnly + SameSite=Lax cookie, 7-day
  expiry, logout, change-password (revokes other sessions), profile editor
  (display name, email, affiliation, ORCID, bio).
- **Document library**: upload via JSON/base64 (validated: extension whitelist,
  magic-byte sniffing, 25 MB cap, sha256 duplicate rejection), folders/tags/
  type/search/filter facets, version history with per-version notes + downloads,
  authenticated download endpoint only, delete removes all stored version files.
- New modules: `research_hub/auth.py`, `research_hub/documents.py`,
  `research_hub/storage.py`; DB adds `users`, `sessions`, `documents`,
  `document_versions` (additive migration on startup).
- Files stored under `data/documents/` — outside all web-served directories.
- All `/api` endpoints (except auth) now require a session; paper events record
  the authenticated actor.
- UI: auth screen, logout button, Documents page (upload modal, table, detail,
  version history), Settings profile + security cards.

### Fixed
- Hash routing after sign-in (hashchange listener was bound only on first boot).
- Request models defined after route registration broke FastAPI body parsing
  (moved above routes).

### Tests
- 44 passing: 22 Command Center + 22 Research Hub (auth setup/login/logout/
  password change/profile, unauthenticated 401s, upload validation, dedupe,
  versioning + downloads, delete-removes-files, paper-link clearing).

### Live verification
- Browser: setup screen → account created → dashboard → documents upload/
  version/download/delete — zero console errors; unauthenticated API calls
  return 401 on the live service.

## v0.3.0 — 2026-11-16 — Research Hub Foundation (Phase 0 + Phase 1)

### Added
- `research_hub/` — flagship product foundation served at http://127.0.0.1:8001:
  - FastAPI app (`app.py`) + domain storage (`db.py`, separate `data/research_hub.db`)
  - Professional SPA UI (vanilla JS/CSS, original brand): sidebar navigation,
    light/dark themes, responsive down to mobile
  - Paper lifecycle tracking across 16 stages with create/edit/delete
  - Append-only status history: every change stores from→to, timestamp, actor
  - Submission board (kanban, 5 columns, Level-1 manual tracking)
  - Dashboard: stat cards, upcoming deadlines, recent-activity timeline
  - Demo-data system: `DEMO DATA — NOT REAL` banner + per-row flag + safe clear
  - Honest placeholders for Phases 2–5 (documents, journals, literature, similarity)
- Command Center integration: Research Hub module card with "Open ↗" link;
  `research_saas` agent now reports real research stats; `Plugin.link` registry field.
- `scripts/start_research_hub.ps1`, `scripts/clean_test_rows.py`
- Project docs: `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `DATA_SOURCES.md`,
  `SECURITY_AND_COMPLIANCE.md`, `CHANGELOG.md`, `docs/05_machine_reality.md`

### Fixed (carried from v0.2.0 hardening)
- api/main.py + core/scheduler.py phantom-import crashes (now verified live)
- Test suite aligned with implementation; per-test temp DBs (no live-DB pollution)
- BOM-safe `new_project.ps1`; BOM-tolerant manifest discovery
- numpy/pandas/streamlit removed (Smart App Control + stdlib-first policy)

### Tests
- 32 passing (`pytest -q`): 22 hub tests + 10 research-hub tests
  (CRUD, status history integrity, summary buckets, search, delete, demo isolation)
- Live smoke verified: UI render (console-clean), kanban board, API flows

### Notes
- Dependencies remain pure-Python only (Windows Smart App Control constraint).
- httpx added as test-only dependency for FastAPI TestClient.

## v0.2.0 — 2026-11-16 — Hub hardening
- Manifest-driven plugin registry, events/metrics tables, hub SDK, dashboard panels,
  Ollama option in AI router, README rewritten to reality, blueprint docs.

## v0.1.0 — baseline
- ChatGPT-generated starter (preserved in git as 838406c).
