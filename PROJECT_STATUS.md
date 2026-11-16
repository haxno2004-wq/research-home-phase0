# PROJECT_STATUS

Product: **HAXNO Research Hub** (flagship) inside **HAXNO AI Command Center** · v0.3.0 · 2026-11-16

## Phase tracker

| Phase | Scope | Status |
|---|---|---|
| 0 | Project audit + reference-image analysis | ✅ Done |
| 1 | Research Hub foundation: architecture, navigation, dashboard, papers + lifecycle tracking, submission board | ✅ Done (this release) |
| 2 | Auth foundation, user profiles, document library (upload/validation/versions) | ⬜ Next |
| 3 | Journal intelligence: data-source adapters (Crossref/OpenAlex/…), manuscript extraction, recommendation engine | ⬜ Planned |
| 4 | Literature survey workspace: discovery, comparison matrix, gap analysis, source-linked drafts | ⬜ Planned |
| 5 | Similarity analysis: local document comparison + honest reporting | ⬜ Planned |
| 6 | Submission workspace: checklists, cover letters, approval workflow | ⬜ Planned (tracking board already live) |
| 7 | Multi-tenant orgs/industry workspaces, roles, analytics | ⬜ Planned |
| 8 | Other Command Center projects (income, paper-trading, content, products) | ⬜ Foundation exists |
| 9 | Testing/commercial prep: security, performance, deployment | ⬜ Planned |

## Working now (all verified by tests + live smoke)

- Research Hub web app: professional sidebar UI, light/dark themes, responsive (desktop/tablet/mobile), on `http://127.0.0.1:8001`
- Paper lifecycle tracking: 16-stage lifecycle, create/edit/delete papers, every status change recorded with from→to, timestamp and actor
- Submission board (kanban, Level-1 manual tracking per the legal workflow)
- Dashboard: live stat cards, upcoming deadlines, recent activity timeline
- Demonstration data system: flagged `DEMO DATA — NOT REAL`, isolated flag, one-click load/clear
- Command Center integration: Research Hub card + "Open ↗" link, real stats via module agent, manifest-registered

## Known limitations (honest list)

1. **No authentication yet** — single local user; service is loopback-only until Phase 2.
2. No document uploads yet (Phase 2); no journal data integrations yet (Phase 3) — the Journal Finder page is an explicit placeholder.
3. Submission statuses are manual entries (by design — Level 1); no journal-API sync.
4. `year` field clearing (setting to null via edit) is not supported in the edit form.
5. Kanban uses buttons/click (no drag-and-drop yet).

## Next task

**Phase 2 — document & user management**: auth foundation (password hashing, sessions), user profiles, document upload with validation, library with folders/tags/versions.
