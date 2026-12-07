# PROJECT_STATUS

Product: **HAXNO Research Hub** (flagship) inside **HAXNO AI Command Center** · v0.10.0 · 2026-12-01

## Phase tracker

| Phase | Scope | Status |
|---|---|---|
| 0 | Project audit + reference-image analysis | ✅ Done |
| 1 | Research Hub foundation: architecture, navigation, dashboard, papers + lifecycle tracking, submission board | ✅ Done |
| 2 | Auth foundation, user profiles, document library (upload/validation/versions) | ✅ Done |
| 3 | Journal intelligence: source adapters (Crossref/OpenAlex/DOAJ), paper DOI verification + references, researcher portfolio, **journal recommendation engine** | ✅ Done |
| 4a | UI refresh + merged navigation: scholarly visual language, sign-in, Papers+Submissions, Literature+Integrity | ✅ Done (2026-11-19) |
| 4b | Literature & Integrity: extraction, source-linked discovery, comparison matrix, local similarity/originality, authorship/AI-use declaration | ✅ Done (2026-11-19, ahead of Nov 23–28) |
| 4c | Research Home: latest papers feed + private local researcher follows | ✅ Done (v0.9.0, 2026-11-20) |
| 4d | Full UI/UX audit at 360/768/1024/1440 px + accessibility hardening | ✅ Done (v0.9.1, 2026-11-21) |
| 4e | Sentinel Layer 1: deterministic local watchdog, health probe, verified backups, bounded restart | ✅ Done (v0.9.2, 2026-11-24) |
| 5 | ORCID portfolio import via public API (ORCID login post-beta) | ✅ Done (v0.9.3, 2026-11-27) |
| Design | Next-generation UI direction lab: five concepts, light/dark tokens, graph view, contrast audit | ✅ Atlas chosen (v0.9.4) · Evidence Desk refresh active (v0.9.6) |
| 4f | Atlas design system + one-hop citation network (stored references + OpenAlex citing works) | ✅ Done (v0.9.4, 2026-11-29) |
| 6 | Submission workspace inside merged Papers: checklists, cover letters, approval workflow | ✅ Done (v0.9.5, 2026-11-29) |
| 7 | Multi-user + security: invites, roles, per-user isolation, rate limits, export/delete | ✅ Done (v0.9.6, 2026-12-01, ahead of schedule) |
| Ops | Ops Desk: multi-agent monitoring (sentinel/flow/security/data_guard), incident lifecycle, notifications, CLI | ✅ Done (v0.10.0, 2026-12-01) |
| Brand | Studio name, logo and static showcase plan | ⏸ Evidencefold is the working name (2026-12-04); execution and spend deferred until project revenue; not cleared or purchased |
| 8 | Other Command Center projects (income, paper-trading, content, products) | ⏸ Deferred for beta |
| 9 | Testing/commercial prep: security, performance, deployment (9a Dec 8–10) | 🟡 Prep: host-agnostic templates ready (2026-12-02); execution blocked on owner inputs |

## Working now (all verified by tests + live smoke + browser)

- **Research Home (Phase 4c, v0.9.0)** — the landing page is now a scholarly
  feed instead of a dashboard:
  - **Latest in my field**: recent OpenAlex works (CC0 metadata), personalized
    with up to two phrases derived locally from the user's **real** papers
    (demo records excluded) or saved sources; 60-day window, 14-day broad
    fallback that says why it is broad.
  - **Following**: recent works (180 days) from researchers the user follows by
    stable OpenAlex author ID. Follows are **private and local**, capped at 20;
    no public profiles, follower counts, likes, comments or posting in beta.
  - **Guardrails**: date bounds, 1900→today sanity, `type:article|review`,
    `is_retracted:false`, DOI/title dedupe; impossible provider records are
    dropped and counted, never shown as latest. Google Scholar and
    ResearchGate are not scraped.
  - **Budgets**: 6-hour SQLite cache, 15-minute manual-refresh cooldown, shared
    30/provider/user/day OpenAlex quota. Save-to-library keeps source + DOI +
    retrieval date.
  - **Rail**: workspace stats, upcoming deadlines, researcher suggestions from
    the current page, and an explicit provider/caching disclaimer.
- **Masthead + workspace rail (v0.9.0; Evidence Desk v0.9.6)** — a sticky top
  header carries the brand, global scholarly search (real Crossref + OpenAlex
  Discover query), Add paper, theme toggle, settings and profile menu. Primary
  sections live in a deep tide rail on desktop and a full-width drawer at narrow
  widths; notification and mail buttons remain honest invite-only-beta
  placeholders. No fake badges or messages.
- **UI/UX audit (v0.9.1)** — all 11 routes verified at 360/768/1024/1440 px:
  no page-level horizontal overflow, compact 109 px tablet header with a
  search overlay, rail above the feed on narrow screens, 32 px header avatar,
  and honest Settings privacy/service wording. Accessibility: skip link,
  `aria-current`, `aria-busy`, dialog focus trap + scroll lock + focus return,
  keyboard-operable table rows, labelled search inputs, disabled states,
  wrapping long metadata, and Lighthouse 1.00 accessibility/best-practices/SEO.
- **Sentinel Layer 1 (v0.9.2)** — a free, local, deterministic watchdog runs
  outside the web process: `GET /healthz` probe, SQLite `quick_check`, disk
  space, verified `sqlite3` backups with freshness checks, expired
  session/cache cleanup and log rotation. A restart command is optional,
  operator-supplied, never shell-interpreted, and bounded by 3 consecutive
  failures, a 30-minute cooldown and 2 restarts/day. Settings → System health
  is **read-only** and shows the last run, disk, backup age and recent
  incidents. Run state lives in `data/sentinel.db`; no AI calls and no
  manuscript/user-data transmission. Layers 2/3 are designed but not enabled.
- **ORCID public-record import (Phase 5, v0.9.3)** — a researcher can import the
  works listed on their public ORCID record by entering their iD:
  - **Strict iD handling**: bare iDs, URLs, `ORCID:` prefixes, spaces and
    lowercase `x` are normalized, then the ISO 7064 11,2 checksum is enforced —
    a typo cannot silently point at another researcher.
  - **Consent-gated and read-only**: `POST /api/orcid/import` requires explicit
    consent and calls `pub.orcid.org/v3.0/{iD}/works`. Only the iD is
    transmitted; no password, OAuth token or private record data is involved.
  - **Honest import**: title, year, venue, DOI and ORCID work type are stored
    with source `orcid` + the retrieval time. Authors omitted by ORCID stay
    blank and are **never inferred**; failures are stored as an honest `error`
    row and shown as "ORCID unavailable", never as placeholder publications.
  - **Safe linking**: new works become published papers; existing non-demo
    papers link by stable ORCID work key, then DOI, then exact normalized
    title+year. Ambiguous title matches are skipped, duplicate/untitled
    summaries are ignored, and demo papers are never matched.
  - **Provenance, not verification**: ORCID rows are provenance only;
    `verified_paper_count()` and verified citations count only
    `crossref`/`openalex`, so an import cannot inflate independent verification.
  - **Limits**: ORCID's Public API licence is **non-commercial** and prohibits
    continuous polling; the integration is user-triggered and beta-only. Set
    `RH_PAID_MODE=1` before any paid pilot: the import endpoint then returns an
    honest 403 before any network call and the Portfolio disables the button.
    ORCID **login** stays post-beta.
- **Atlas design + citation network (v0.9.4, 2026-11-29)** — the chosen Atlas
  direction is the live UI, and Literature → **Network** turns a verified paper
  into a one-hop citation graph:
  - **Design**: warm-paper light tokens (default) and a deep-navy dark theme,
    Reading Room serif titles, Lumen spacing/motion, restyled masthead, search,
    auth panel, toasts, buttons, avatars and brand SVG/favicon. The five-
    direction lab and decision record stay in `docs/design/`.
  - **Graph sources**: only **stored OpenAlex references** and **OpenAlex
    citing works** (`/works?filter=cites:{id}`, 25 shown of the provider total).
    Edges are typed: solid navy = connected work cites the seed, dashed copper =
    seed cites the connected work. Shared keywords are never drawn as edges.
  - **Honest states**: one hop only; node size is degree in this view, not a
    citation count; partial/empty/unavailable states are labelled; references
    without an OpenAlex ID stay listed but unlinked.
  - **Interaction**: synchronized graph/list selection, keyboard activation,
    focus dimming, detail panel with source + retrieval date, capped scrolling
    list (640 px desktop / 440 px tablet / 60vh phone), mobile order
    graph → detail → list, short `W…` OpenAlex IDs.
  - **Budgets**: citing works cached 24 hours (`openalex_citing`); live calls
    share the 30/provider/user/day OpenAlex cap.
  - **Verified**: 4 new network tests, **115 total passing**; isolated audit on
    DOI `10.1038/nature14539` returned 25 stored references and 25 of 106,309
    citing works (51 nodes / 50 edges); 360/768/1024/1440 px plus dark 1440
    with zero horizontal overflow and zero console errors; Lighthouse 1.0
    accessibility/best-practices/SEO; contrast light ≥5.1:1, dark ≥6.92:1.
- **Submission workspace (Phase 6, v0.9.5, 2026-11-29)** — each paper now has a
  submission pack:
  - **Checklist from stored facts**: journal selection, DOAJ listing, licence,
    APC, review process and expected publication time come only from the stored
    DOAJ/OpenAlex recommendation run, with source + retrieval date. Unknown
    facts stay "unknown"; known negatives (APC applies, not in DOAJ) are done
    with a caution detail. Four author tasks are explicit and never inferred.
  - **Stored-only cover letter**: title, authors, journal and the profile's
    affiliation/email/display name, plus an optional verbatim authorship/AI-use
    declaration. No novelty, fit or acceptance claims; the author edits and
    approves the text.
  - **Draft → approved → submitted**: approval needs a signed-in human and only
    blocks on required to-do items; marking submitted moves a pre-submission
    paper to `submitted` and records actor + timestamp. New attempts keep prior
    packs in history.
  - **Exports**: server-generated text; **Print / PDF** isolates the pack for a
    clean browser print. HAXNO never submits to journals.
  - **Journal filtering**: OpenAlex conferences/workshops/repositories are
    excluded from the journal dropdown when the stored type is known; legacy
    candidates without a type are kept rather than guessed.
- **Multi-user security (Phase 7, v0.9.6, 2026-12-01)** — the beta is now
  invite-only with real accounts and server-side isolation:
  - **Invites**: an administrator creates one-time codes that are hashed at
    rest, expire after 7 days by default, and can be revoked. The invitee sets
    their own username and password; registration is throttled at 10 attempts
    per IP per hour. No email is sent — the code is shown once for manual
    sharing.
  - **Roles + admin console**: admin/researcher roles. Admins can invite,
    revoke, promote/demote, reset a password (generated temporary password or
    chosen) and read the audit log. The last administrator cannot be demoted or
    deleted while other accounts exist; every admin action is audited.
  - **Isolation**: papers, lifecycle events, documents/versions, extracted text,
    library items, comparison matrices, similarity runs, declarations,
    submission packs, follows, ORCID imports and API usage are scoped by the
    signed-in user in server-side queries. Cross-user reads and writes are
    refused.
  - **Account controls**: a locally built ZIP export (`data.json` + every stored
    document version) and password-confirmed deletion that removes the account,
    its rows and its stored files. Admin audit entries are retained as security
    records with no manuscript content.
  - **Transport/API hardening**: double-submit CSRF (`rh_csrf` +
    `X-CSRF-Token`) on state-changing API calls; login throttling at 5 failures
    per 15 minutes per identifier + IP; CSP, `X-Frame-Options: DENY`, nosniff,
    no-referrer and a permissions policy; HSTS and Secure cookies when the
    request is HTTPS. Safe first-run setup, login and invite registration are
    the only CSRF-exempt API paths.
  - **Verified**: 16 new Phase 7 tests; **141 total passing** with 1
    Starlette/httpx deprecation warning; `node --check` passes. The suite covers
    cross-account papers/documents/library/comparisons, one-time and expired
    invites, throttling, role enforcement, last-admin protection, audit
    entries, CSRF, ZIP export and password-confirmed deletion. Deployment is
    still required before real users.
- **Evidence Desk UI (v0.9.6, 2026-12-01)** — the Codex redesign is the active
  visual layer: mineral/tide/coral palette (teal `#0F626B`, coral `#C76B4D`,
  tide rail `#15313A`), split auth page, workspace home, icon navigation, and
  system-UI controls with Cambria reserved for reading titles. Earlier Atlas
  layers remain in `style.css`; Evidence Desk is active last. Copy uses sentence
  case ("Research home", "Papers & submissions", "Literature & integrity",
  "Journal finder"). Mobile fixes include wrapping section tabs, a stretched
  single-column home rail (the 505 px min-content overflow is gone), a 46 px
  drawer with open/close labels, Escape-to-close with focus return, and
  `aria-label`s on icon-only controls. Route changes use View Transitions only
  when supported and motion is allowed; the initial sign-in render does not.
- **Literature & Integrity (Phase 4b, v0.8.0)** — all five tabs are real except
  the postponed Drafts tab:
  - **Discover**: live Crossref + OpenAlex search, merged/deduplicated by DOI
    or title, source badges + retrieval dates, OpenAlex CC0 abstracts.
    Identical searches hit a **24-hour local SQLite cache**; live calls are
    capped at **30/provider/user/day** with visible usage.
  - **Library**: save/dedupe (DOI or title+year), manual entry, filter, tags,
    notes, paper link, CSV export — no guessed metadata.
  - **Compare**: editable comparison matrices; rows from saved sources
    prefill only real stored fields; empty cells stay "Not available".
  - **Originality**: local-only similarity (5-word shingle Jaccard + token
    cosine + paragraph matches with character offsets), stored runs, explicit
    coverage disclaimer. Also a deterministic **writing-quality report**
    (sentence length, estimated readability, passive indicators, citation
    markers, overused words) and an append-only, timestamped
    **authorship/AI-use declaration** with generated disclosure.
  - **Drafts**: honest "not in the beta" placeholder (no fake editor).
  - **Local extraction**: DOCX (stdlib), TXT/MD/TEX/CSV/BIB, PDF via pure-Python
    `pypdf 7.1.1`; text is keyed to the document version and never transmitted.
    `.doc`/`.rtf`/`.zip` and scanned PDFs fail with explicit instructions.
- **Scholarly UI refresh + merged workspaces (Phase 4a)**: warm-paper/serif
  design, split sign-in page, **Papers & Submissions** in one workspace
  (manuscripts tab + submission-board tab), and **Literature & Integrity** in
  one section (Discover/Library/Compare/Originality/Drafts). `#/submissions`
  and `#/similarity` remain aliases. Sign-in accepts **username or email**
  (case-insensitive email). ORCID identity badge on the portfolio.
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
- Research Hub web app: Evidence Desk masthead + tide workspace rail, light/dark
  themes, responsive, on `http://127.0.0.1:8001` — behind the session layer.
- Paper lifecycle tracking: 16-stage lifecycle, create/edit/delete papers, every
  status change recorded with from→to, timestamp and the authenticated actor.
- Submission board (kanban, Level-1 manual tracking per the legal workflow).
- Research Home: live latest-papers feed, private follows, workspace stats,
  deadlines, recent activity via the rail/portfolio, and provider disclaimers.
- Demonstration data system: flagged `DEMO DATA — NOT REAL`, isolated flag,
  one-click load/clear (6 demo papers currently loaded).
- Command Center integration: Research Hub card + "Open ↗" link, real stats via
  module agent, manifest-registered.

## Known limitations (honest list)

1. **Invite-only accounts, no email delivery** — Phase 7 ships multi-user
   accounts, admin/researcher roles and server-side isolation. Invite codes and
   temporary passwords are shown once to the administrator for manual sharing;
   there is no email sending, self-service password reset, email verification,
   SSO or organization/team model. An admin reset is the only recovery path.
2. **HTTP on loopback until deployment** — no TLS yet. CSRF, login/registration
   throttling and security headers now ship; Secure cookies and HSTS activate
   only when the app sees HTTPS (Phase 9). `deploy/` now has host-agnostic
   templates, but no host, domain or certificate has been provisioned and no
   production restore drill has run. Local restore and rollback rehearsals
   passed on 2026-12-04 and 2026-12-07. There is no password-recovery email
   flow.
3. Uploads use base64 JSON bodies (avoids a multipart dependency); fine for the
   25 MB cap, can be revisited for very large files.
4. ORCID iDs are checksum-validated and a public ORCID record can be imported,
   but **ORCID login/ownership verification** stays post-beta. Imported work
   summaries are public-record metadata, not independent Crossref/OpenAlex
   verification; ORCID often omits authors, so those fields remain blank and are
   never inferred. ORCID's Public API licence is **non-commercial** and prohibits
   continuous polling — the integration is beta-only. `RH_PAID_MODE=1` disables
   the import endpoint and shows the reason before any paid pilot; keeping import
   on in a paid pilot still requires a written ORCID licence.
5. **Text extraction is text-layer only** — DOCX/TXT-family plus PDF via
   pure-Python `pypdf`; scanned PDFs need OCR (not available), and legacy
   `.doc`/`.rtf`/`.zip` are rejected with conversion instructions. Extraction
   is local and version-keyed; it is never transmitted.
6. **OpenAlex is usage-based freemium (2026)**: verification uses one list
   call; a recommendation run uses up to two (~$0.002); each uncached Discover
   search costs one small list call per provider. The 24-hour SQLite cache and
   the 30/provider/user/day cap bound typical use; set `OPENALEX_API_KEY` in
   `.env` for a 10× budget (free key). Citation totals come from Crossref only.
7. Recommendation matching is **lexical** (phrase search + keyword overlap) —
   no semantic models, no AI; scores are estimates, not acceptance odds.
8. Reference lists reflect OpenAlex indexing only; unindexed cited works are
   labelled "not indexed" (an absent entry is not evidence of an error).
9. **Literature & Integrity** ships real Discover/Library/Compare/Originality
   tabs; **Drafts is postponed** until after the beta and shown as an honest
   placeholder. Similarity compares only documents the user uploaded and
   extracted — it is an estimate, not a plagiarism verdict and not web-scale.
   ORCID public-record import shipped in Phase 5 (v0.9.3); ORCID login stays
   post-beta. No AI humanizer by policy.
10. `year` field clearing (setting to null via edit) is not supported in the
    paper edit form; kanban uses buttons/click (no drag-and-drop yet).
11. **Research Home is provider-indexed, not exhaustive or real-time.**
    OpenAlex coverage varies by field/publisher; Google Scholar and ResearchGate
    are not scraped. Personalization is a two-phrase lexical match, not topic
    modelling or AI. Follows are a private local list (max 20) — public
    profiles, follower counts, likes, comments and posting remain post-beta;
    Phase 7 added accounts and isolation, not a social layer. Author
    identity/ORCID comes from OpenAlex and is not independently verified.

## Next task

**Launch plan (authoritative for the next 30 days):**
`docs/06_launch_plan_30_days.md` — target invite-only public beta on
**2026-12-15**, hard cap 2026-12-19. Decisions approved 2026-11-19:
**invite-only accounts**, **free-tier Linux VPS** (no paid fallback until
project revenue), **focused UI refresh**, **ORCID public import now / OAuth
login post-beta**, **originality check against uploaded library only**, **no AI
humanizer** (rejected; approved replacement: authorship/AI-use declaration +
deterministic writing-quality report). Owner action items: start the free-tier
VPS account, add the deployment SSH key, and obtain the free OpenAlex key before
more than five active testers. The domain is **deferred**; use a free subdomain
or a temporary tunnel for the smoke phase. Phase 8 is deferred. Phase 7 is
complete; deployment is the only remaining gate before onboarding.
Beta cost: **₹0** while the free-tier VPS and free subdomain/tunnel hold. A paid
host or domain waits for project revenue. No separate database server is needed
— SQLite + WAL + nightly backups is sufficient for 5–50 invited researchers;
PostgreSQL is only for multi-instance hosts or PaaS with ephemeral disk.

**Phase 4a — UI refresh + merged navigation: ✅ Done (v0.7.0, 2026-11-19).**
Scholarly visual refresh, working sign-in paths only, Papers+Submissions merged,
Literature+Similarity+Originality merged into "Literature & Integrity", email
login, 60 tests passing.

**Phase 4b — Literature & Integrity: ✅ Done (v0.8.0, 2026-11-19).**
Local DOCX/PDF/TXT extraction with version-keyed storage, source-linked
discovery with a 24-hour cache and per-user quotas, saved library with dedupe,
editable comparison matrices, local similarity with matched passages,
deterministic writing-quality report, and append-only authorship/AI-use
declarations. Drafts remains a post-beta placeholder. 74 tests passed at the
time.

**Phase 4c — Research Home feed + private follows: ✅ Done (v0.9.0, 2026-11-20).**
Dashboard replaced by an OpenAlex-indexed latest-papers feed with personalized
and Following tabs, private local follows (max 20), author suggestions,
date/type/retraction validation, 6-hour cache, 15-minute refresh cooldown,
shared daily quota, save-to-library, and a compact workspace/deadline rail.
The top masthead gained global scholarly search, settings, a profile menu and
honest notification/mail beta panels (the Evidence Desk refresh later restored a
tide workspace rail while keeping the masthead). Demo papers never steer
personalization. 82 tests passing; live smoke covered follow/unfollow, Following
feed, save-to-library, cooldown, header search and zero console errors.

**Phase 4d — Full UI/UX audit + accessibility: ✅ Done (v0.9.1, 2026-11-21).**
Audited all 11 routes at 360, 768, 1024 and 1440 px on an isolated test instance.
Fixed the 64 px avatar leak, reduced the tablet masthead from ~200 px to 109 px
with a floating search overlay, moved the home rail above the feed on narrow
screens, fixed a same-second asset-cache bug, and made Settings describe data
egress truthfully. Added skip navigation, `aria-current`/`aria-busy`, accessible
dialogs with focus trap and return, keyboard-operable table rows, labelled
search fields, disabled states and long-text wrapping. Lighthouse 1.00 on
accessibility, best practices and SEO; zero console errors; 82 tests passing.

**Phase 4e — Sentinel Layer 1 watchdog: ✅ Done (v0.9.2, 2026-11-24).**
Added a stdlib-only operations watchdog that runs outside the web process:
health probe against `/healthz`, read-only SQLite `quick_check`, disk-space
warning, verified backup creation with a 48-hour freshness window, deletion of
expired sessions and search-cache rows only, and log rotation. Restart is
optional, requires an operator-supplied JSON command, is never run through a
shell, and is bounded by a 3-failure threshold, 30-minute cooldown and 2/day
cap. Added a read-only Settings → System health card and authenticated
`/api/sentinel/status`. Documented in `SENTINEL.md` with systemd and Windows
Task Scheduler examples. Verified on an isolated instance: first run WARN
(created and verified a backup, purged one cache row), second run OK, zero
console errors. 92 tests passing (10 new Sentinel tests). The first live run on
8001 created a verified backup and purged 5 expired cache rows; the second run
was OK. Scheduling on the real deployment waits for the VPS; Layers 2/3 remain
disabled.

**Phase 5 — ORCID public-record import: ✅ Done (v0.9.3, 2026-11-27).**
Added a consent-gated import of the works on a public ORCID record through the
read-only Public API v3.0. iDs are normalized and checksum-validated before any
call; only the iD is transmitted. Imported title, year, venue, DOI and work type
carry source `orcid` + retrieval time; missing authors stay blank and are never
inferred; failures are recorded and shown as "ORCID unavailable" rather than
placeholder publications. Re-imports link by stable ORCID work key, then DOI,
then exact normalized title+year; ambiguous matches and duplicate/untitled
summaries are skipped, and demo papers are never matched. ORCID rows do not
count toward `verified_paper_count()` or verified citations. 19 new ORCID tests
and 111 total passing; isolated 8002 smoke imported 6 real public works, skipped
1 duplicate/untitled summary, kept verified counts at 0 and produced 0 new / 6
linked on re-import. ORCID's Public API licence is **non-commercial** and
prohibits continuous polling, so the integration is beta-only and must be
reviewed, licensed or removed before any revenue-generating launch. ORCID login
stays post-beta.

**Atlas design system + citation network: ✅ Done (v0.9.4, 2026-11-29).**
The lab compared five directions — **Reading Room, Lumen, Atlas, Swiss Index and
Aurora** — each with light/dark tokens, type, motion and a Research Home +
Literature network preview. **Atlas was chosen and shipped in v0.9.4**; the
Evidence Desk refresh (v0.9.6) now supplies the active visual layer while
retaining the Atlas structure, dark theme and network styles. The lab,
contrast results and decision record stay
at `docs/design/DESIGN_DIRECTIONS.md`; the Google Deep Review / PaperOrchestra
comparison and the "verified by construction" positioning are at
`docs/COMPETITIVE_ANALYSIS_GOOGLE_2026.md`.

The network is built only from stored OpenAlex references and OpenAlex citing
works, cached 24 hours. An isolated audit on real DOI `10.1038/nature14539`
returned 25 stored references and 25 of 106,309 citing works (51 nodes / 50
edges). The UI was verified at 360/768/1024/1440 px plus dark 1440 px with zero
horizontal overflow and zero console errors; Lighthouse reported 1.0
accessibility, best practices and SEO, and contrast passed in both themes. Four
network tests were added; **115 tests pass**.

**Phase 6 — Submission workspace: ✅ Done (v0.9.5, 2026-11-29).**
Each paper now builds a submission pack from stored DOAJ/OpenAlex facts and
explicit author tasks: checklist, stored-metadata cover letter, optional
verbatim declaration, draft → approved → submitted with actor + timestamp, text
export and pack-only Print / PDF. Unknown facts never block approval; known
negatives are shown as done with caution; HAXNO never submits for the author.
OpenAlex conferences/workshops/repositories are filtered out of journal options
when their type is known. Ten new tests bring the suite to **125 passing**; the
isolated browser audit covered 360/768/1024/1440 px plus dark mode with zero
overflow, zero console errors, ≥24 px targets and contrast 4.8–15.27:1 (light)
/ 6.92–13.33:1 (dark). The full workflow, history and export states were
exercised, and print emulation showed only the pack (two A4 pages).

**Phase 7 — Multi-user + security: ✅ Done (v0.9.6, 2026-12-01, ahead of schedule).**
Invite-only registration with one-time, hashed, 7-day invites; admin/researcher
roles; server-side `user_id` scoping on every research table; admin console for
invites, roles, password resets and the audit log; last-admin protection;
login throttling (5 failures / 15 minutes per identifier + IP) and registration
throttling (10 attempts / IP / hour); double-submit CSRF; CSP/XFO/nosniff/
no-referrer/permissions headers; HSTS + Secure cookies on HTTPS; and local ZIP
export plus password-confirmed account deletion. The Codex **Evidence Desk**
redesign landed at the same time: mineral/tide/coral palette, split auth,
workspace home, sentence-case navigation, wrapping tabs, a stretched mobile home
rail, a 46 px drawer with open/close labels and Escape focus return, and
route-only View Transitions. Sixteen new tests bring the suite to **141
passing** (1 Starlette/httpx deprecation warning). Isolated browser audit at
360/768/1024/1440 px in light and dark: zero page-level overflow, zero console
errors, no targets below 24 px, automated contrast sampling with no text below
3:1, and visible keyboard focus rings. Auth, home, admin, settings, literature,
journals and papers screens were reviewed, including the 360 px "Your data" card,
the System health card and the mobile drawer. No email is sent; admins share
invite codes and temporary passwords manually.

**Ops Desk — autonomous monitoring: ✅ Done (v0.10.0, 2026-12-01).**
A standalone, stdlib-only `ops/` package now runs a deterministic master plus
four narrow sub-agents: `sentinel` (the only writer, wrapping the existing
watchdog self-heal allow-list), `flow` (public + authenticated journey and
latency), `security` (defensive, origin-locked headers, cookies, CSRF, role
boundary, exposure and TLS checks) and `data_guard` (read-only schema, foreign
keys, orphans, newest-backup `quick_check`, log traceback count). The master
fingerprints findings, opens/updates/escalates/reopens incidents, auto-resolves
after two healthy checks, applies the severity and re-notification policy, and
records every transition in `data/ops.db`; reports are written without local
paths or secrets. Notifications default to a local JSONL log, with opt-in free
ntfy/Telegram/webhook channels mirrored locally. AI triage is off by default,
hard-capped and advisory only; it never chooses or executes an action. The CLI
(`python -m ops check|loop|status|incidents|ack|resolve|report|notify-test|
prune|config`) is ASCII-safe on legacy Windows consoles, and exit codes are
0 healthy/idle/locked, 1 warn/critical, 2 error/config. No agent edits code,
schema, configuration or research data; restart needs both `RH_OPS_ALLOW_RESTART`
and a tested `RH_RESTART_CMD` and remains off. Verification: **20 Ops tests**
and **161 passing** overall (1 existing Starlette/httpx deprecation warning);
an isolated live smoke on loopback port 8017 with a throwaway database and a
dedicated researcher monitor account passed flow (11 checks), security (16
checks incl. one login, role and CSRF) and data guard (5 checks), and Sentinel
created its first verified backup with no open incident. No scheduler is
installed yet; only one scheduler (`ops check` every five minutes or `ops loop`)
may run, and the SQLite lease prevents overlap.

**Agent handoff + relay — automatic failover: ✅ Working (2026-12-02).**
`HANDOFF.md` is the shared board and `scripts/handoff.py` is its only writer.
`scripts/relay.py` runs whichever worker holds the pen, classifies the outcome
(clean, limit, unavailable, error) and moves the pen instead of retrying blindly;
`.handoff/PAUSE` stops every cycle and `scripts/relay_task.ps1` keeps a windowless
loop in the Startup folder. Freebuff now runs through `scripts/freebuff_driver.py`,
which drives the official interactive Freebuff CLI 0.2.38 through a UTF-8 prompt
file and waits for Freebuff's own `chat-messages.json` completion flag; a turn
only counts with a non-null completion time and a non-error `run-state.json`, so
an interrupted session is never reported as work done. It never claims a run
that did not finish. Reviews may run while their phase waits on the owner, and a
worker's own handover is never advanced twice. The owner-review exemption only
applies when a review/verify/audit verb is the task's first word, so a deployment
task that merely mentions `verify` stays parked without its inputs. **220 tests
pass, 1 POSIX-only permission test skipped** (1 existing Starlette/httpx warning).
Freebuff's free hours are limited (observed 5/day in limited mode), not unlimited,
and its login stays manual.

**Deployment prep — Phase 9a: 🟡 Templates ready (2026-12-02).**
`deploy/` now contains a host-agnostic Caddyfile, Caddy/server env templates,
systemd units for the app, Sentinel, Ops Desk and nightly backups, a narrow
optional sudoers rule, and a full runbook. The app unit keeps the service on
`127.0.0.1:8001`, runs as `haxno`, loads `.env` from outside git and writes only
`data/` and `logs/`. `deploy/backup.py` (stdlib only) archives a consistent
SQLite snapshot plus every uploaded document with SHA-256 digests, verifies the
archive, restores into an empty directory and prunes only old
`haxno-backup-*.tar.gz` files; offsite copy is an explicit mounted-directory
argument, not a provider assumption. Tests cover round-trip restore, tamper
rejection, pruning, CLI errors and the templates' loopback/hardening/secret
rules. **Nothing was deployed:** no server was touched, no DNS or certificate
exists and no owner credential was invented. A **local restore rehearsal** ran on
2026-12-04 against a copy of the live database (6 papers, 1 user, 0 documents)
plus a synthetic document: `quick_check` was `ok`, counts matched and both
SHA-256 digests matched. A **production** restore drill on the VPS still has not
run.

**Branding — parent name: ⏸ Evidencefold is the working name (2026-12-04); execution deferred until project revenue.**
The owner rejected **Veriloquy** on 2026-12-04 as a poor fit for the research
website; the 2026-12-01 approval is superseded. **HAXNO Research Hub** remains
the flagship product. On 2026-12-04 the owner confirmed **parent/studio-only**
scope and selected **Evidencefold** to take forward for a professional trademark
search and a registrar checkout — **no purchase, reservation or clearance yet**.
`branding/NAMING_DECISION_MEMO.md` is the dated record: USPTO exact searches are
clear for `evidencefold` (the live **EVIDENCE FOLDER** class-016 mark remains a
risk), UKIPO Similar returns no matching marks, `evidencefold.com` shows no
registry record at about $11.81/year, and no exact UK company or
GitHub/npm/PyPI namespace was found. The second-pass alternative **Witnessfold**
is namespace-clean but not trademark-clean (UKIPO: THE DARK PICTURES WINTERFOLD,
classes 9/41/42); **HAXNO Labs** remains a fallback only with explicit risk
acceptance (`haxno.com` marketplace listing; live HANNO in classes 9/35/42/44).
The Folded V mark and the `veriloquy-*.svg` files stay on hold until the search
and registrar checks are complete. **Owner decision 2026-12-04:** keep
Evidencefold as the working name but defer all name execution — no professional
search, domain purchase, logo work or registrar spend — until the Research Hub
and the other in-hand projects are finalized and generating revenue. Branding
spend will be funded from project earnings. The prepared quote pack is **on
hold and has not been sent**. See `docs/07_zero_spend_finalization.md`. Before
public use: professional trademark search (classes 9/42, US/UK/EU), registrar
checkout, company-registry check, handles and an OFL wordmark font.

**Next — zero-spend beta finalization (critical path).** The templates and
runbook are ready, but nothing new ships until the host exists. Required
zero-cost owner inputs: the free-tier Linux VPS, the deployment SSH key and the
free OpenAlex key before more than five testers. The paid domain is **deferred**
until project revenue; use a free subdomain or a temporary Cloudflare Tunnel for
the 3–5 tester smoke phase (see `docs/07_zero_spend_finalization.md`). Then
follow `deploy/README.md`: non-root service user, SSH-key-only access, firewall
22/80/443, create the first administrator through an SSH tunnel **before** public
exposure, Caddy/Let's Encrypt TLS, systemd restart policy, `.env` outside git,
nightly backups plus an executed restore drill, one scheduler only (Sentinel
timer or Ops Desk, not both), and a clean-browser staging smoke. Beta onboarding
stays targeted at Dec 15 with the Dec 19 hard cap; scope is cut before quality if
the host inputs slip further. No branding spend is allowed before the revenue
gate. After the free beta, the first revenue track is a fixed-scope **Research
Hub paid pilot/onboarding service** (owner, 2026-12-04); see
`docs/08_paid_pilot_readiness.md`. No billing is built into the beta and no
price is set.

# Original Phase 1 tracker (superseded entries kept for history)

- v0.3.0 shipped the foundation: architecture, navigation, dashboard, papers,
  submission board, demo system.
