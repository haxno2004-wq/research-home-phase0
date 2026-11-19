# PROJECT_STATUS

Product: **HAXNO Research Hub** (flagship) inside **HAXNO AI Command Center** · v0.7.0 · 2026-11-19

## Phase tracker

| Phase | Scope | Status |
|---|---|---|
| 0 | Project audit + reference-image analysis | ✅ Done |
| 1 | Research Hub foundation: architecture, navigation, dashboard, papers + lifecycle tracking, submission board | ✅ Done |
| 2 | Auth foundation, user profiles, document library (upload/validation/versions) | ✅ Done |
| 3 | Journal intelligence: source adapters (Crossref/OpenAlex/DOAJ), paper DOI verification + references, researcher portfolio, **journal recommendation engine** | ✅ Done |
| 4a | UI refresh + merged navigation: scholarly visual language, sign-in, Papers+Submissions, Literature+Integrity | ✅ Done (2026-11-19) |
| 4b | Literature & Integrity: extraction, source-linked discovery, comparison matrix, local similarity/originality, authorship/AI-use declaration | ⬜ Next (Nov 23–28) |
| 5 | ORCID portfolio import via public API (ORCID login post-beta) | ⬜ Planned (Nov 29–30) |
| 6 | Submission workspace inside merged Papers: checklists, cover letters, approval workflow | ⬜ Planned (Dec 1–2) |
| 7 | Multi-user + security: invites, roles, per-user isolation, rate limits, export/delete | ⬜ Planned (Dec 3–7) |
| 8 | Other Command Center projects (income, paper-trading, content, products) | ⏸ Deferred for beta |
| 9 | Testing/commercial prep: security, performance, deployment (9a Dec 8–10) | ⬜ Planned |

## Working now (all verified by tests + live smoke + browser)

- **Scholarly UI refresh + merged workspaces (Phase 4a)**: warm-paper/serif
  design, split sign-in page, **Papers & Submissions** in one workspace
  (manuscripts tab + submission-board tab), and **Literature & Integrity** in
  one section (Discover/Library/Compare/Originality/Drafts). `#/submissions`
  and `#/similarity` remain aliases. Sign-in accepts **username or email**
  (case-insensitive email). ORCID identity badge on the portfolio.
  Literature/Integrity tabs are honest Phase 4b placeholders — no fake results.
- **Journal Finder (Phase 3)**: candidate journals from DOAJ (CC0 open-access
  metadata) and OpenAlex, matched to a paper's title/abstract/keywords via
  local two-word-phrase search + keyword-overlap scoring. Cards show real
  publisher/license/APC/review facts (DOAJ) and works count/citations/
  h-index (OpenAlex) with source + retrieval date; filters for license,
  APC-free and DOAJ-listed. Explicitly an estimate — never an acceptance
  prediction. One run stored per paper (replace on re-run).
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
- **Abstract + keywords** stored per paper, editable, shown on the detail page.
- **Authentication foundation (Phase 2)**: first-run setup creates a local
  administrator account; password hashing with stdlib scrypt (salted);
  opaque session tokens stored as SHA-256 digests; HttpOnly + SameSite=Lax
  cookie; 7-day expiry; logout; password change revokes other sessions.
  Sign-in accepts username or email (case-insensitive); no email sending or
  ORCID OAuth yet.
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
   no login rate limiting while loopback-only. No password-recovery flow yet
   (local reset procedure documented as future work).
3. Uploads use base64 JSON bodies (avoids a multipart dependency); fine for the
   25 MB cap, can be revisited for very large files.
4. ORCID values are stored as entered; ORCID API verification is a later phase.
5. **No document text extraction yet** — Journal Finder analyses the paper's
   title/abstract/keywords plus any text pasted into the finder (PDF/DOCX
   extraction lands with Phase 4/5).
6. **OpenAlex is usage-based freemium (2026)**: verification uses one list
   call; a recommendation run uses up to two (~$0.002). Keyless daily budget
   (~$0.10, shared per IP) covers typical single-user use; set
   `OPENALEX_API_KEY` in `.env` for a 10× budget (free key). Citation totals
   come from Crossref only.
7. Recommendation matching is **lexical** (phrase search + keyword overlap) —
   no semantic models, no AI; scores are estimates, not acceptance odds.
8. Reference lists reflect OpenAlex indexing only; unindexed cited works are
   labelled "not indexed" (an absent entry is not evidence of an error).
9. **Literature & Integrity** tabs are explicit Phase 4b placeholders; ORCID
   profile import arrives in Phase 5. No AI humanizer by policy — originality
   is local-library only, never a plagiarism verdict.
10. `year` field clearing (setting to null via edit) is not supported in the
    paper edit form; kanban uses buttons/click (no drag-and-drop yet).

## Next task

**Launch plan (authoritative for the next 30 days):**
`docs/06_launch_plan_30_days.md` — target invite-only public beta on
**2026-12-15**, hard cap 2026-12-19. Decisions approved 2026-11-19:
**invite-only accounts**, **free-tier Linux VPS** (fallback: paid small VPS),
**focused UI refresh**, **ORCID public import now / OAuth login post-beta**,
**originality check against uploaded library only**, **no AI humanizer**
(rejected; approved replacement: authorship/AI-use declaration + deterministic
writing-quality report). Owner action items: start the free-tier VPS account by Nov 23, domain
by Nov 30, free OpenAlex key before >5 active testers. Phase 8 is deferred.
Beta cost: domain only if the free-tier VPS holds, otherwise ~₹500/month. No
separate database server is needed — SQLite + WAL + nightly backups is
sufficient for 5–50 invited researchers; PostgreSQL is only for multi-instance
hosts or PaaS with ephemeral disk.

**Phase 4a — UI refresh + merged navigation: ✅ Done (v0.7.0, 2026-11-19).**
Scholarly visual refresh, working sign-in paths only, Papers+Submissions merged,
Literature+Similarity+Originality merged into "Literature & Integrity", email
login, 60 tests passing.

**Next — Phase 4b (Nov 23–28)**: source-linked discovery, comparison matrix,
local similarity and originality check, authorship/AI-use declaration, plus
PDF/DOCX extraction and a local search cache/per-user quotas to protect
external API budgets.

# Original Phase 1 tracker (superseded entries kept for history)

- v0.3.0 shipped the foundation: architecture, navigation, dashboard, papers,
  submission board, demo system.
