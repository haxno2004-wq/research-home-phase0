# PROJECT_STATUS

Product: **HAXNO Research Hub** (flagship) inside **HAXNO AI Command Center** · v0.4.0 · 2026-11-16

## Phase tracker

| Phase | Scope | Status |
|---|---|---|
| 0 | Project audit + reference-image analysis | ✅ Done |
| 1 | Research Hub foundation: architecture, navigation, dashboard, papers + lifecycle tracking, submission board | ✅ Done |
| 2 | Auth foundation, user profiles, document library (upload/validation/versions) | ✅ Done (this release) |
| 3 | Journal intelligence: data-source adapters (Crossref/OpenAlex/…), manuscript extraction, recommendation engine | ⬜ Next |
| 4 | Literature survey workspace: discovery, comparison matrix, gap analysis, source-linked drafts | ⬜ Planned |
| 5 | Similarity analysis: local document comparison + honest reporting | ⬜ Planned |
| 6 | Submission workspace: checklists, cover letters, approval workflow | ⬜ Planned (tracking board already live) |
| 7 | Multi-tenant orgs/industry workspaces, roles, analytics | ⬜ Planned |
| 8 | Other Command Center projects (income, paper-trading, content, products) | ⬜ Foundation exists |
| 9 | Testing/commercial prep: security, performance, deployment | ⬜ Planned |

## Working now (all verified by tests + live smoke + browser)

- **Authentication foundation (Phase 2)**: first-run setup creates a local
  administrator account; password hashing with stdlib scrypt (salted);
  opaque session tokens stored as SHA-256 digests; HttpOnly + SameSite=Lax
  cookie; 7-day expiry; logout; password change revokes other sessions.
- **Document library (Phase 2)**: upload PDF/DOCX/DOC/TXT/MD/TEX/CSV/BIB/RTF/ZIP
  with extension whitelist + magic-byte sniffing + 25 MB cap; duplicate-content
  rejection (sha256); folders, tags, type, search/filter facets; version history
  with per-version download; files stored outside web-served directories and
  served only through authenticated downloads; deletion removes all version files.
- **Researcher profile**: display name, email, affiliation, ORCID (stored as
  entered — verification arrives later), bio.
- Research Hub web app: professional sidebar UI, light/dark themes, responsive,
  on `http://127.0.0.1:8001` — now behind the session layer.
- Paper lifecycle tracking: 16-stage lifecycle, create/edit/delete papers, every
  status change recorded with from→to, timestamp and the authenticated actor.
- Submission board (kanban, Level-1 manual tracking per the legal workflow).
- Dashboard: live stat cards, upcoming deadlines, recent activity timeline.
- Demonstration data system: flagged `DEMO DATA — NOT REAL`, isolated flag,
  one-click load/clear (6 demo papers currently loaded).
- Command Center integration: Research Hub card + "Open ↗" link, real stats via
  module agent, manifest-registered.

## Known limitations (honest list)

1. **Single administrator account** — multi-user accounts, roles and orgs arrive
   in Phase 7; row-level `user_id` scoping is already in place for documents.
2. HTTP on loopback only — no TLS yet (Secure cookie flag + HTTPS at Phase 9);
   no login rate limiting while loopback-only.
3. Uploads use base64 JSON bodies (avoids a multipart dependency); fine for the
   25 MB cap, can be revisited for very large files.
4. ORCID values are stored as entered; ORCID API verification is a later phase.
5. No document *content* analysis yet — text extraction lands with Phase 3/5.
6. Journal Finder / Literature / Similarity pages remain explicit placeholders.
7. `year` field clearing (setting to null via edit) is not supported in the
   paper edit form; kanban uses buttons/click (no drag-and-drop yet).

## Next task

**Phase 3 — Journal intelligence**: data-source adapters (Crossref, OpenAlex,
DOAJ first — permissions per DATA_SOURCES.md), manuscript text extraction,
research-domain identification, journal recommendation engine with verified
metrics + source attribution, recommendation explanations.

# Original Phase 1 tracker (superseded entries kept for history)

- v0.3.0 shipped the foundation: architecture, navigation, dashboard, papers,
  submission board, demo system.
