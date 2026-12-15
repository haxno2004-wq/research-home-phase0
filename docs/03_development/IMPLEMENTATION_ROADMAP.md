# Implementation Roadmap

**Product:** Research Platform (Research Hub)  
**Version:** 0.10.0 (existing)  
**Status:** Draft  
**Date:** 2026-12-10

## 1. Development Approach

Vertical development slices. Each slice contains:

1. Product requirement
2. UX design
3. Frontend implementation
4. Backend implementation
5. Database integration
6. Tests
7. Independent code review
8. Documentation
9. Integration verification

No builder approves its own implementation. Security reviewer and code reviewer remain
independent. Parallel agents used for independent tasks (e.g., UI design system and
database schema planning). Git branches/worktrees used for parallel implementation.
No concurrent edits to the same files.

## 2. Recommended Development Order

| Slice | Module | Description | Priority |
|---|---|---|---|
| S1 | Application foundation & navigation | Shell, nav, global search, theme, settings | P0 |
| S2 | Authentication & user accounts | Login, register, profile, password, RBAC (mostly exists) | P0 |
| S3 | Researcher dashboard & For You feed | Homepage feed, followed authors, rail (mostly exists) | P0 |
| S4 | Discovery Engine | Search, filter, sort, save to library (mostly exists) | P0 |
| S5 | Literature Intelligence | Saved library, comparison matrices, local extraction (mostly exists) | P1 |
| S6 | Manuscript Studio | Editor, drafts, version history, reference management | P1 |
| S7 | Journal Intelligence | Journal search, scope, publisher, submission requirements | P1 |
| S8 | JournalSwitch | Compare requirements, formatting differences, export | P2 |
| S9 | Research Integrity | Similarity, citation validation, declarations (mostly exists) | P1 |
| S10 | Submission Manager | Checklist, status, revision tracking, dates (mostly exists) | P1 |
| S11 | Publication Tracker | Track submitted/revised/accepted/published | P0 |
| S12 | Research Collaboration Studio | Workspaces, members, roles, comments, versions | P2 |

Adjust order if the architecture audit identifies dependencies.

## 3. Slice Details

### S1 — Application Foundation & Navigation

**Objectives:**
- Confirm shell (masthead, side rail, hash router) works across breakpoints
- Global search wired to Crossref + OpenAlex
- Theme toggle (light/dark) persisted
- Settings page with honest privacy/service wording

**Acceptance criteria:**
- All 11 existing routes render at 360/768/1024/1440 px
- No page-level horizontal overflow
- Skip link, ARIA attributes, dialog focus trap present
- Settings → System health read-only (Sentinel)

**Backend:** None new (existing shell routes).
**Frontend:** `index.html`, `app.js` navigation and search handlers.
**Database:** None.
**Tests:** Existing UI/UX audit (v0.9.1), responsive checks.

### S2 — Authentication & User Accounts

**Objectives:**
- Verify invite-only registration flow end-to-end
- Verify role-based access (admin vs researcher)
- Verify per-user `user_id` scoping on all API endpoints
- Verify CSRF protection on state-changing calls

**Acceptance criteria:**
- Setup creates first admin; 409 if already set up
- Login throttling (5 failures/15 min)
- Registration throttling (10/IP/hour)
- Admin cannot remove own admin role if sole admin
- Last administrator cannot be deleted while other accounts exist

**Backend:** `auth.py`, `app.py` auth routes (exist).
**Frontend:** `app.js` auth state, login/register forms, profile menu.
**Database:** `users`, `sessions`, `invites`, `admin_audit`, `login_attempts` tables (exist).
**Tests:** `test_orcid.py`, `test_phase7.py`, existing auth tests.

### S3 — Researcher Dashboard & For You Feed

**Objectives:**
- Portfolio page aggregates researcher's real records
- For You feed shows latest OpenAlex works + followed authors
- Feed validation guards (date bounds, type, retracted, dedupe)
- Private follows (cap 20, no public profiles)

**Acceptance criteria:**
- Feed items labelled by source and type
- No public member directories, followers, likes, comments, posting
- Broad fallback labelled when no personal signal
- 6 h cache, 15 min refresh cooldown

**Backend:** `homefeed.py`, `app.py` feed routes, `app.py:1255` portfolio (exist).
**Frontend:** `app.js` feed and portfolio renderers.
**Database:** `followed_authors`, `papers`, `search_cache`, `api_usage` (exist).
**Tests:** Existing Phase 4c tests.

### S4 — Discovery Engine

**Objectives:**
- Search by title, author, DOI, keywords
- Filter and sort results
- Display metadata with source attribution
- Save papers to library (DOI/title dedupe)

**Acceptance criteria:**
- Only search phrase transmitted (no manuscript)
- Results cached 24 h, capped 30/provider/user/day
- Provider failures reported honestly, never guessed
- Unavailable fields rendered as "unavailable"

**Backend:** `literature.py`, `app.py` lit routes, `sources/` (exist).
**Frontend:** `app.js` search results UI.
**Database:** `search_cache`, `api_usage`, `literature_items`, `paper_sources` (exist).
**Tests:** Existing literature tests.

### S5 — Literature Intelligence

**Objectives:**
- Saved library with tags/notes
- Comparison matrices with user-defined columns
- Local text extraction (DOCX/TXT/PDF)
- Writing-quality indicators (deterministic, no rewrite)

**Acceptance criteria:**
- Matrix rows reference saved sources; empty cells never auto-filled
- Extraction version-keyed (new version = stale older text)
- Writing report never rewrites text
- Similarity labelled as estimate, not plagiarism

**Backend:** `literature.py`, `documents.py`, `extract.py`, `writing.py`, `similarity.py` (exist).
**Frontend:** `app.js` library, matrix, extraction, writing UIs.
**Database:** `literature_items`, `comparison_matrices`, `comparison_rows`, `document_texts`, `similarity_runs` (exist).
**Tests:** Existing Phase 4b tests.

### S6 — Manuscript Studio

**Objectives:**
- Manuscript editor with structured academic sections
- Save drafts, version history
- Reference management
- Citation assistance
- Export options

**Acceptance criteria:**
- Drafts saved per-user, object-scoped
- Version history append-only
- Export produces plain text / structured output
- No fabricated citations

**Backend:** `documents.py` (document library, reusable), `db.py` papers table.
**Frontend:** New editor UI (does not exist yet).
**Database:** `documents`, `document_versions` tables (exist).
**Tests:** New tests for editor save/version/export.

### S7 — Journal Intelligence

**Objectives:**
- Journal search by scope/publisher
- Display indexing information where verifiable
- Submission requirements
- Source links
- Distinguish unavailable metrics from verified metrics

**Acceptance criteria:**
- No invented impact factors, rankings, acceptance rates
- Metrics real and source-labelled
- Unavailable metrics labelled unavailable

**Backend:** `journals.py` (recommendation exists; search needs expansion), `sources/doaj.py`, `sources/openalex.py`.
**Frontend:** New journal search UI (does not exist yet).
**Database:** `journal_recommendations` table (exists).
**Tests:** New tests for journal search/display.

### S8 — JournalSwitch

**Objectives:**
- Compare journal requirements side by side
- Compare manuscript formatting requirements
- Show formatting differences
- Export manuscripts in supported formats

**Acceptance criteria:**
- Never guarantee journal acceptance
- Formatting differences clearly shown
- Export in supported formats only

**Backend:** `submissions.py` (journal options exist), new comparison logic.
**Frontend:** New comparison UI.
**Database:** Existing tables reusable.
**Tests:** New tests for comparison/export.

### S9 — Research Integrity

**Objectives:**
- Local similarity analysis (shingle Jaccard + cosine)
- Citation validation
- Reference consistency
- Authorship/AI-use declarations

**Acceptance criteria:**
- Similarity compared only against selected documents
- Never claimed as plagiarism determination
- Declarations append-only, signed-in author required
- No AI tool inferred if not named

**Backend:** `similarity.py`, `integrity.py` (exist).
**Frontend:** Existing similarity/integrity UIs.
**Database:** `similarity_runs`, `authorship_declarations` (exist).
**Tests:** Existing Phase 4b integrity tests.

### S10 — Submission Manager

**Objectives:**
- Submission checklist per journal
- Journal-specific requirements
- Submission status tracking
- Revision tracking
- Important dates

**Acceptance criteria:**
- Checklist items are explicit user toggles, never inferred
- Cover letter fills only stored fields
- Approval is signed-in human action with actor + timestamp
- Prior attempts retained

**Backend:** `submissions.py` (exist).
**Frontend:** Existing submission workspace UI.
**Database:** `submission_packs` table (exists).
**Tests:** Existing Phase 6 tests.

### S11 — Publication Tracker

**Objectives:**
- Track submitted manuscripts
- Track revisions
- Track accepted manuscripts
- Track published papers
- Record publication details

**Acceptance criteria:**
- Publication details with source attribution
- Status transitions via 16-stage lifecycle
- No acceptance guarantees

**Backend:** `db.py` papers table (16-stage lifecycle exists), `submissions.py`.
**Frontend:** Portfolio views need publication tracking UI (partially exists).
**Database:** `papers` table (exists).
**Tests:** New tests for publication status transitions.

### S12 — Research Collaboration Studio

**Objectives:**
- Private research workspaces
- Project members with roles (owner, administrator, editor, commenter, viewer)
- Comments
- Document versions
- Review and approval workflow
- Collaborative editing (beta)

**Acceptance criteria:**
- Backend-enforced permissions
- First author/admin controls project access
- Authorship and editing permissions separate
- No public profiles or community features

**Backend:** New collaboration module (does not exist).
**Frontend:** New collaboration UI (does not exist).
**Database:** New tables needed (projects, collaborators, permissions, comments).
**Tests:** New tests for RBAC, cross-user isolation.

## 4. Documentation to Produce

| Document | Purpose | Status |
|---|---|---|
| docs/PRODUCT_REQUIREMENTS.md | Product vision + requirements | Created |
| docs/EXISTING_FEATURE_AUDIT.md | Feature inventory with statuses | Created |
| docs/IMPLEMENTATION_ROADMAP.md | This document | Created |
| docs/ARCHITECTURE_DECISIONS.md | Significant technology choices | To create |
| docs/KNOWN_ISSUES.md | Open bugs and limitations | To create |
| docs/QA_TEST_REPORT.md | Per-slice test results | To create per slice |
| docs/BETA_TEST_PLAN.md | Private beta plan | To create later |
| docs/BETA_FEEDBACK_REPORT.md | Beta feedback consolidation | To create later |
| docs/BETA_RELEASE_NOTES.md | Beta release notes | To create later |
| docs/PRODUCTION_DEPLOYMENT_PLAN.md | Production deployment | To create later |
| docs/PRODUCTION_SECURITY_CHECKLIST.md | Production security | To create later |
| docs/BACKUP_AND_RECOVERY.md | Backup/recovery procedures | To create later |
| docs/ROLLBACK_PLAN.md | Rollback procedure | To create later |
| docs/PRODUCTION_OPERATIONS.md | Production ops | To create later |

## 5. Definition of Done per Slice

A slice is complete only when:

- Product requirement implemented
- UX design reviewed
- Frontend implemented and responsive
- Backend implemented with per-user scoping
- Database integration tested (additive migration if needed)
- Unit + integration + API tests passing
- Independent code review passed (not self-approved)
- Security review passed (no critical/high findings)
- Documentation updated
- Integration verification by orchestrator
- No regression in full test suite

## 6. Known Limitations (from existing audit)

- No browser/render server for Playwright E2E tests
- No .venv (packages installed globally)
- Model discrepancy: Nemotron 3.5 Super VL not verified (active: deepseek-v4.1-flash-free)
- Codex explicitly excluded
- Freebuff optional, not required
- ORCID import beta-only until licence reviewed for revenue-generating launch
