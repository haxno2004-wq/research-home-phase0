# CHANGELOG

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
