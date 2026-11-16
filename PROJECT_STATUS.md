# PROJECT_STATUS

Product: **HAXNO Research Hub** (flagship) inside **HAXNO AI Command Center** · v0.5.0 · 2026-11-16

## Phase tracker

| Phase | Scope | Status |
|---|---|---|
| 0 | Project audit + reference-image analysis | ✅ Done |
| 1 | Research Hub foundation: architecture, navigation, dashboard, papers + lifecycle tracking, submission board | ✅ Done |
| 2 | Auth foundation, user profiles, document library (upload/validation/versions) | ✅ Done |
| 3 | Journal intelligence — **part 1 done (this release)**: source adapters (Crossref/OpenAlex/DOAJ), paper DOI verification + reference lists, researcher portfolio. Part 2 next: manuscript extraction, journal recommendation engine | 🟨 In progress |
| 4 | Literature survey workspace: discovery, comparison matrix, gap analysis, source-linked drafts | ⬜ Planned |
| 5 | Similarity analysis: local document comparison + honest reporting | ⬜ Planned |
| 6 | Submission workspace: checklists, cover letters, approval workflow | ⬜ Planned (tracking board already live) |
| 7 | Multi-tenant orgs/industry workspaces, roles, analytics | ⬜ Planned |
| 8 | Other Command Center projects (income, paper-trading, content, products) | ⬜ Foundation exists |
| 9 | Testing/commercial prep: security, performance, deployment | ⬜ Planned |

## Working now (all verified by tests + live smoke + browser)

- **Verified external sources (Phase 3)**: paper DOI verification against
  **Crossref** and **OpenAlex** plus a **DOAJ** journal check — each result
  stored with its source and retrieval date; failures are shown honestly as
  "unavailable"/"not found" and never filled with invented values. Indexed
  reference lists (top 25, OpenAlex) render with "not indexed" badges where a
  cited work is absent from the index. Only DOI/ISSN identifiers are
  transmitted — uploaded documents never leave the machine.
- **Researcher Portfolio** (`#/portfolio`): presentation-ready identity header
  (ORCID link, affiliation, bio), stat tiles, publications table with DOI
  links, verified-citations tile that reports **"Data unavailable"** until
  something is actually verified (never a fake 0), activity, deadlines,
  document totals, print/PDF export with a dedicated print stylesheet.
- **Abstract + keywords** stored per paper (additive migration), editable,
  shown on the detail page.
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
  on `http://127.0.0.1:8001` — behind the session layer.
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
6. **OpenAlex is usage-based freemium (2026 pricing)**: list calls used for
   reference lists draw from a small keyless daily budget; a free API key is
   planned before any scaled use. Citation totals come from Crossref only.
7. Reference lists reflect OpenAlex indexing only; unindexed cited works are
   labelled "not indexed" (an absent entry is not evidence of an error).
8. Journal Finder / Literature / Similarity pages remain explicit placeholders
   (journal recommendation engine is the next task).
9. `year` field clearing (setting to null via edit) is not supported in the
   paper edit form; kanban uses buttons/click (no drag-and-drop yet).

## Next task

**Phase 3 part 2 — Journal intelligence**: manuscript text extraction
(PDF/DOCX, pure-Python), research-domain identification, journal
recommendation engine with verified metrics + source attribution, and
recommendation explanations. Free OpenAlex API key registered first.

# Original Phase 1 tracker (superseded entries kept for history)

- v0.3.0 shipped the foundation: architecture, navigation, dashboard, papers,
  submission board, demo system.
