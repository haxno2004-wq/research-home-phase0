# Existing Feature Audit

**Product:** Research Platform (Research Hub)  
**Version:** 0.10.0  
**Date:** 2026-12-10  
**Inspection basis:** Full source read of `research_hub/` (app.py, auth.py, db.py, literature.py, homefeed.py, journals.py, documents.py, submissions.py, integrity.py, similarity.py, writing.py, orcid.py, extract.py, textproc.py, textstore.py, sentinel.py, storage.py, account.py, sources/), `research_hub/static/` (index.html, app.js, style.css), ARCHITECTURE.md, PROJECT_STATUS.md, full test suite (241 passed, 1 skipped).

## Feature Inventory

### Authentication & User Accounts

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Password hashing (scrypt) | Working | `auth.py:57-74` | Stdlib-only, per-user salt |
| Session management (opaque tokens, SHA-256 digests) | Working | `auth.py`, `app.py:60-65` | 7-day TTL, digest-only storage |
| Login (username/email) | Working | `app.py:367-383` | With throttling (5 failures/15 min) |
| Logout | Working | `app.py:414-418` | Revokes session token |
| Setup (first-run admin account) | Working | `app.py:348-364` | 409 if already set up |
| Invite-only registration | Working | `app.py:386-411` | One-time codes, hashed at rest |
| Registration throttling | Working | `auth.py` | 10 attempts/IP/hour |
| Profile update | Working | `app.py:428-430` | display_name, email, affiliation, orcid, bio |
| Change password | Working | `app.py:433-447` | Requires current password |
| Account export (ZIP) | Working | `app.py:452-463` | data.json + document versions |
| Account deletion | Working | `app.py:466-482` | Password-confirmed, last-admin guard |
| Role-based access (admin/researcher) | Working | `app.py:487-512` | RBAC, admin audit |
| Invite management (create/revoke) | Working | `app.py:533-559` | Admin only |
| Admin audit log | Working | `app.py:562-564` | Append-only, no manuscript content |
| Double-submit CSRF | Working | `app.py:89-113` | 403 JSONResponse on mismatch |
| CSRF exempt routes | Working | `app.py:43-45` | setup, login, register |
| Login attempt logging | Working | `auth.py` | Hashed identifier/IP keys |

### Papers & Lifecycle Tracking

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Create paper | Working | `app.py:631-637` | 16-stage lifecycle |
| List papers (filter/status/search) | Working | `app.py:625-628` | User-scoped |
| Get paper (with sources) | Working | `app.py:647-651` | Object-scoped via `_require_paper` |
| Update paper | Working | `app.py:654-663` | Object-scoped |
| Change status | Working | `app.py:666-677` | Actor = authenticated user |
| Delete paper | Working | `app.py:680-684` | Object-scoped |
| Lifecycle metadata endpoint | Working | `app.py:606-609` | Statuses, labels, buckets |

### Document Library

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Upload document (base64) | Working | `app.py:710-723` | Validation, dedupe, 25 MB cap |
| List documents | Working | `app.py:696-702` | Filter by q/folder/type/tag/paper |
| Document facets | Working | `app.py:705-707` | Filter counts |
| Get document | Working | `app.py:740-745` | Object-scoped |
| Update document | Working | `app.py:748-756` | Metadata only |
| Delete document | Working | `app.py:759-763` | Removes all versions |
| Download document | Working | `app.py:766-776` | Authenticated, private storage |
| New version upload | Working | `app.py:726-737` | Immutable version records |
| Duplicate detection | Working | `documents.py:60-67` | sha256-based |
| Document types | Working | `documents.py:20-21` | manuscript, reference, notes, etc. |

### Discovery Engine (Crossref/OpenAlex)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Literature search | Working | `app.py:964-971` | Crossref + OpenAlex, 24 h cache |
| Search quota (30/provider/user/day) | Working | `literature.py:23` | Per-user per-day cap |
| Save to library | Working | `app.py:986-992` | DOI/title dedupe |
| List saved library | Working | `app.py:980-983` | Searchable |
| Update saved item | Working | `app.py:995-1003` | Tags/notes |
| Delete saved item | Working | `app.py:1006-1010` | Object-scoped |
| Usage tracking | Working | `app.py:974-977` | Per provider per day |

### Journal Intelligence

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Journal recommendation | Working | `app.py:863-879` | DOAJ + OpenAlex, lexical scoring |
| Get recommendations | Working | `app.py:882-885` | Stored per paper |
| Score labelled as estimate | Working | `journals.py:83-134` | Never acceptance prediction |
| Terms extracted locally | Working | `journals.py:24-46` | textproc, no AI/external call |

### DOI Verification & References

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Verify paper (Crossref) | Working | `app.py:793-808` | DOI only transmitted |
| Verify paper (OpenAlex) | Working | `app.py:809-810` | DOI only transmitted |
| DOAJ journal check | Working | `app.py:831-838` | By ISSN |
| Reference list (OpenAlex) | Working | `app.py:816-828` | Replaces previous list |
| Get references | Working | `app.py:842-845` | Stored references |
| Citation network (one-hop) | Working | `app.py:848-860` | Stored referenced_works |

### Research Home Feed (Phase 4c)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Latest feed (OpenAlex) | Working | `app.py:1015-1017` | 6 h cache, 60-day window |
| Feed refresh | Working | `app.py:1020-1022` | 15 min cooldown |
| Following feed | Working | `app.py:1025-1027` | 180-day window |
| Following refresh | Working | `app.py:1030-1032` | Manual refresh |
| List follows | Working | `app.py:1035-1038` | Capped at 20 |
| Follow author | Working | `app.py:1041-1047` | Private, local |
| Unfollow author | Working | `app.py:1050-1054` | Object-scoped |
| Feed validation guards | Working | `homefeed.py` | Date bounds, type, retracted, dedupe |
| Broad fallback | Working | `homefeed.py` | 14-day window when no signal |

### Comparison Matrices (Phase 4b)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Create matrix | Working | `app.py:1064-1070` | User-defined columns |
| Get matrix | Working | `app.py:1073-1078` | Object-scoped |
| Update matrix | Working | `app.py:1081-1090` | Columns/title |
| Delete matrix | Working | `app.py:1093-1097` | Object-scoped |
| Add row | Working | `app.py:1100-1108` | Links to saved source |
| Update row | Working | `app.py:1111-1117` | Cell values |
| Delete row | Working | `app.py:1120-1124` | Object-scoped |

### Local Extraction & Writing

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Extract document text | Working | `app.py:897-920` | Local (DOCX/TXT/PDF via pypdf) |
| Get extracted text | Working | `app.py:923-930` | Version-keyed |
| Extraction status | Working | `app.py:933-935` | Per-document status |
| Writing report | Working | `app.py:938-959` | Deterministic indicators, no rewrite |

### Research Integrity (Phase 4b)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Similarity run | Working | `app.py:1129-1138` | Local shingle Jaccard + cosine |
| Similarity result | Working | `app.py:1141-1146` | Latest + history |
| Authorship declaration | Working | `app.py:1149-1167` | Append-only, AI-use attestation |
| Get declaration | Working | `app.py:1149-1153` | Latest + history |

### Submission Workspace (Phase 6)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Get submission pack | Working | `app.py:1172-1188` | Paper + pack + history + journal options |
| Preview submission pack | Working | `app.py:1191-1199` | Checklist + declaration toggle |
| Save submission pack | Working | `app.py:1202-1213` | Draft state |
| Approve submission pack | Working | `app.py:1216-1223` | Signed-in human action |
| Mark submitted | Working | `app.py:1228-1237` | Status transition |
| Export submission pack | Working | `app.py:1240-1250` | Text export |

### Researcher Portfolio

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Portfolio aggregate | Working | `app.py:1255-1288` | Stats, verified counts, deadlines, documents |
| Verified citation sum | Working | `app.py:1266-1278` | Labelled as unavailable when none |

### ORCID Import (Phase 5)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| ORCID import | Working | `app.py:1291-1311` | Consent-gated, iD only transmitted |
| ORCID validation | Working | `orcid.py` | ISO 7064 checksum |
| ORCID disabled in paid mode | Working | `app.py:1300-1301` | Non-commercial licence |

### Demonstration Data

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Demo load | Working | `app.py:1316-1318` | Labelled `DEMO DATA — NOT REAL` |
| Demo clear | Working | `app.py:1321-123` | User-scoped |

### Shell / Frontend

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| SPA shell (index.html) | Working | `index.html` | Hash router, masthead, side rail |
| Global search | Working | `app.js` | Crossref + OpenAlex Discover |
| Theme toggle (light/dark) | Working | `app.js:75-85` | localStorage persistence |
| Skip link | Working | `index.html:13` | Accessibility |
| ARIA attributes | Working | `index.html`, `app.js` | Dialog focus trap, scroll lock, focus return |
| Responsive (360/768/1024/1440) | Working | `style.css` | Verified at breakpoints |
| Demo banner | Working | `index.html:133-136` | Labelled, clearable |

### Operations (Ops Desk)

| Feature | Status | Evidence | Notes |
|---|---|---|---|
| Health probe (`/healthz`) | Working | `app.py:569-579` | No user data exposed |
| Sentinel status | Working | `app.py:617-620` | Read-only watchdog status |
| Ops Desk CLI | Working | `ops/cli.py` | check, loop, status, incidents, etc. |
| Sentinel Layer 1 | Working | `ops/agents/sentinel_agent.py` | Health probe, SQLite quick_check, backups |

## Summary by Status

| Status | Count | Features |
|---|---|---|
| Working | ~85 | All listed above with file:line evidence |
| Partially working | 0 | None identified |
| UI only | 0 | None — all UI has backing API |
| Demonstration only | 2 | Demo load/clear (labelled, isolated) |
| Not implemented | — | Collaborative editing, real-time collaboration, journal formatting export, publication tracker UI |
| Broken | 0 | None (241 tests pass) |

## Gaps vs. Product Requirements

| Gap | Module | Priority |
|---|---|---|
| Real-time collaborative editing | Collaboration Studio | P3 |
| Journal formatting export (specific formats) | JournalSwitch | P2 |
| Publication tracker UI views | Publication Tracker | P0 (backend exists, frontend views needed) |
| Research topics tracking | Discovery Engine | P2 |
| Citation assistance in editor | Manuscript Studio | P2 |
| Autosave | Manuscript Studio | P2 |
| Comments on documents | Collaboration Studio | P2 |
| Review and approval workflow | Collaboration Studio | P2 |

## Reusable Code

All backend modules listed above are reusable. The frontend `app.js` provides the API client pattern (`api()` helper with CSRF token injection) and UI component patterns that can be extended. The database schema (26 tables in `db.py:64-373`) is comprehensive and additive-migration ready.
