# Research Hub — 30-Day Public Beta Plan

**Version:** 1.5 · **Written:** 2026-11-19 · **Updated:** 2026-12-02 ·
**Status:** approved — invite-only
beta on a free-tier VPS; Phase 6 submission workspace and Phase 7 multi-user
security shipped, Evidence Desk UI refresh live; deployment is the remaining
gate. ORCID public import is beta-only / login post-beta (decisions in §7).

**Target:** invite-only public beta on **2026-12-15** (27 days), with a
hard buffer to **2026-12-18**. Open self-signup is a post-beta milestone, not
part of this window.

---

## 0. Honest scope statement

No software can be promised "error-free". What this plan *can* enforce:

- every feature ships with tests (`pytest`, temp DBs, no live-DB pollution);
- every phase ends green: tests pass, no console errors on the changed UI,
  no secrets committed, honest "unavailable" on provider failure;
- every phase is a git tag + DB backup, so rollback is one command;
- external data always carries source + retrieval date — never invented;
- one staging deployment is exercised before the public URL opens.

**What "complete" means on day 27:** a researcher can sign in with an invite,
manage papers/documents, verify a DOI, get journal candidates, run a literature
survey, compare documents locally, prepare a submission pack, export/delete
their data — on HTTPS, with daily backups and a restore drill completed.

**Scope cuts that make 27 days realistic:**

| Deferred / rejected | Why |
|---|---|
| Phase 8 (income/trading/content/products modules) | unrelated to Research Hub launch |
| Open self-signup + email verification | needs email infrastructure, abuse controls, more legal review |
| Organizations / team workspaces / billing | personal workspaces are enough for a 5–20 researcher beta |
| AI-generated literature claims / embeddings | lexical + evidence-linked only; no fabricated synthesis |
| **AI "humanizer" / detector evasion** | **rejected:** rewriting AI text to appear human-written misrepresents authorship, conflicts with journal AI-disclosure policies, and breaks the no-fake-content rule. Replaced by authorship/AI-use disclosure + a writing-quality report. |
| Web of Science API | paid Clarivate entitlement; use ORCID public API + Crossref + OpenAlex |
| Institutional SSO (eduGAIN/Shibboleth) | requires federation agreements; beta uses invite + email, ORCID login post-beta |
| Web-scale plagiarism corpus | paid/licensed (Turnitin/iThenticate); originality check is local-library only |
| Journal auto-submission | legally and operationally unsafe; manual approval stays |
| Multi-node scaling | single instance + SQLite handles the beta cohort |
| Mobile apps | responsive web already exists |

Assumption: **3–4 focused hours/day**. At 1–2 h/day, cut the writing-quality
report and delay beta by ~1 week. At 6+ h/day, pull deployment forward.

---

## 1. Phase schedule (critical path)

| Phase | Dates | Days | Scope | Exit gate |
|---|---|---|---|---|
| **4a** UI refresh + merged navigation | Nov 19–22 | 4 | Scholarly visual refresh (typography, restrained palette, ORCID/institution identity), sign-in page (invite/email; ORCID import visible), merge **Papers + Submissions** into one workspace, merge **Literature + Similarity + Originality** into one section | Navigation reduced; no fake/non-working auth buttons; tests + browser smoke |
| **4b** Literature & Integrity | Nov 23–28 | 6 | Text extraction, source-linked discovery, saved survey library, comparison matrix, local similarity with matched passages, local originality check + authorship/AI-use declaration | Upload → extract → search → matrix → compare works; documents never leave the machine; tests + one live smoke. **✅ Done 2026-11-19 (v0.8.0, ahead of schedule)** |
| **4c** Research Home + top navigation | Nov 20–22 | 2 | OpenAlex-only Research Home feed (Latest/Following), up to two real local signals, private follows capped at 20, source/date guardrails, caching + quota; top masthead with global scholarly search, settings, profile menu and honest notification/mail placeholders | Real provider data only; demo records never personalize; no fake badges/messages; tests + live smoke. **✅ Done 2026-11-20 (v0.9.0, ahead of schedule)** |
| **4d** UI/UX audit + accessibility | Nov 21 | 1 | All routes at 360/768/1024/1440 px; header/rail responsiveness, avatar scoping, modal focus/scroll behaviour, keyboard rows, ARIA state, long-text wrapping, honest Settings data-egress wording | No page-level overflow at any tested width; Lighthouse 1.00 accessibility/best-practices/SEO; zero console errors; tests pass. **✅ Done 2026-11-21 (v0.9.1)** |
| **4e** Sentinel Layer 1 watchdog | Nov 21 (tagged Nov 24) | 1 | Deterministic local watchdog outside the web process: `/healthz`, DB quick check, disk, verified backups, expired-only cleanup, log rotation, bounded restart; read-only Settings card | First run WARN then OK on isolated instance; 3-failure/30-min/2-per-day restart limits tested; no AI or manuscript transmission; tests pass. **✅ Done 2026-11-24 (v0.9.2)** |
| **5** ORCID portfolio import | Nov 29–30 | 2 | Public ORCID API lookup by iD, import works with consent, verified-profile display, source + retrieval date | Import shows real ORCID records or honest "unavailable"; no OAuth tokens stored. **✅ Done 2026-11-27 (v0.9.3, ahead of schedule)** |
| **4f** Atlas design + citation network | Nov 28–29 | 1 | Atlas tokens live (light-first + dark), Literature Network built from stored OpenAlex references + OpenAlex citing works, typed edges, synchronized graph/list/detail, 24-hour cache | No invented edges; partial/empty states labelled; 360/768/1024/1440 + dark audit with zero overflow; Lighthouse 1.0; tests. **✅ Done 2026-11-29 (v0.9.4, ahead of schedule)** |
| **6** Submission workspace | Dec 1–2 | 2 | Per-journal checklist from stored facts, cover-letter template using real metadata only, draft → approved → submitted workflow, status history (inside merged Papers workspace) | No invented facts; approval recorded with actor + timestamp; tests. **✅ Done 2026-11-29 (v0.9.5, ahead of schedule)** |
| **7** Multi-user + security | Dec 3–7 | 5 | Invite-only accounts, roles (admin/researcher), per-user scoping on **all** tables, admin reset, audit log, login/API rate limits, CSRF tokens, data export/delete | Cross-user isolation tests pass; admin can invite/reset; export + delete verified. **✅ Done 2026-12-01 (v0.9.6, ahead of schedule)** |
| **9a** Deployment + hardening | Dec 8–10 | 3 | Free-tier Linux VPS, TLS, systemd, secrets, backups + restore drill, logging/monitoring, security headers, privacy/ToS drafts, staging smoke | Restore from backup verified; 0 critical/high security findings; staging stable |
| **Beta onboarding** | Dec 11–12 | 2 | 3–5 friendly researchers, onboarding guide, feedback form, fix P1s | ≥3 users complete a real workflow; no P1 open |
| **Buffer / launch** | Dec 13–15 | 3 | Bug fixes only, no new features; launch review; **launch Dec 15** | Rollback rehearsed; launch checklist signed off |
| Hypercare | Dec 16–18 | 3 | Daily triage, backups checked, fixes | Stable 3-day window |

Phase 8 stays deferred; Phase 9's full commercial work (billing, DPA,
pen-testing) continues after beta. The hard cap is **Dec 19** (30 days); any
slip beyond Dec 15 uses the Dec 16–18 hypercare window, then cuts scope rather
than quality.

---

## 2. Phase acceptance criteria (the part models must not drift from)

### Phase 4a — UI refresh + merged navigation
- Focused scholarly refresh: academic typography, restrained palette, dense
  metadata tables, ORCID iD/institution identity, clear source badges. Inspired
  by research-platform conventions — **no copied logos, trade dress or text**.
- Sign-in page offers only working paths: invite code + email/password; ORCID
  import is exposed after sign-in. **Do not render institutional-SSO or ORCID
  login buttons until they actually work.**
- Merge **Papers + Submissions** into one workspace; keep the one-paper-to-many-
  submissions data model intact.
- Merge **Literature Survey + Similarity** into one "Literature & Integrity"
  section with tabs: Discover, Library, Compare, Originality, Drafts.
- Tests: routing/nav, sign-in, merge views render with empty data, no console
  errors; browser smoke once.

### Phase 4b — Literature & Integrity — ✅ Done (v0.8.0, 2026-11-19)
- Extract text locally from **DOCX/TXT/MD** with stdlib (`zipfile` + XML);
  **PDF** via `pypdf` only if it installs cleanly on this machine — otherwise
  show "PDF extraction unavailable" and accept pasted text (never fake it).
- Store extracted text with page/paragraph offsets; extraction is local only.
- Discovery uses existing adapters (Crossref/OpenAlex/DOAJ) with a local
  result cache (SQLite) to protect API budgets; every result stores source +
  retrieval date; dedupe by DOI/title.
- Comparison matrix columns are user-editable; missing values show
  "not available" — never auto-filled guesses.
- Local similarity: shingle/Jaccard + token cosine against library documents;
  show overall estimate + matched passages with offsets; deterministic, no
  external calls.
- Originality check is **local-library only**; label: "similarity estimate —
  not a plagiarism determination; compares only documents you uploaded".
- **Authorship/AI-use declaration:** checkbox + timestamp + statement stored in
  the submission pack; generates a journal-style AI-use disclosure. It is an
  attestation, **not** automated detection and **not** a humanizer.
- Writing-quality report (deterministic): sentence length, passive-voice
  indicators, readability estimate, citation completeness — suggestions only,
  no automatic rewriting.
- Tests: extraction fixtures, mocked search, cache hit/miss, citation insert,
  similarity edge cases (identical = 100%, disjoint = 0%), declaration audit,
  access control.
- **Shipped notes:** `pypdf 7.1.1` installed cleanly (pure Python, no native
  DLLs), so PDF extraction is enabled. Shipped limits: 10 compared documents,
  first 100,000 words per document, 25 stored passages, 24-hour search cache,
  30 live calls/provider/user/day. Drafts remains an honest post-beta
  placeholder. 74 tests pass; live smoke covered all five tabs, a real
  Crossref+OpenAlex search, library save/delete, matrix edit/reload/delete,
  with zero console errors.

### Phase 4c — Research Home + top navigation — ✅ Done (v0.9.0, 2026-11-20)
- **Research Home replaces Dashboard** as the landing page. Feed data comes only
  from **OpenAlex open metadata**; Google Scholar and ResearchGate are never
  scraped. "Latest" means provider-indexed, not exhaustive or real-time.
- **Latest in my field** uses at most **two** locally derived two-word phrases
  from the user's real papers (demo records excluded) or saved sources. With no
  signal, or when personalized queries return nothing, it falls back to a broad
  recent-articles feed and says why.
- **Following** queries works from followed researchers by stable OpenAlex
  author ID. Follows are **private and local**, capped at 20. Public profiles,
  follower counts, likes, comments and posting remain post-beta; Phase 7 shipped
  accounts and isolation, not a social layer. Authors without a stable ID show
  an honest "no author ID" marker instead of a dead follow button.
- **Guardrails:** 60/14/180-day windows, sane years (1900 → today),
  `type:article|review`, `is_retracted:false`, title required, DOI/title dedupe.
  Invalid provider records are dropped and counted, never displayed as newest.
- **Budgets:** 6-hour SQLite cache, 15-minute manual-refresh cooldown, shared
  30/provider/user/day OpenAlex quota. Stale cache is labelled with the live
  provider error.
- **Top masthead navigation** (replaced the left sidebar at v0.9.0; the
  Evidence Desk refresh later restored a tide workspace rail while keeping the
  masthead): brand, global scholarly search that runs a real Crossref + OpenAlex
  Discover query, notifications and mail buttons with **honest beta
  placeholders** (no fake counts or messages), theme toggle, settings, profile
  menu and Add paper. Responsive menu at narrow widths. Settings is reachable
  from both the gear and the profile menu; `#pageTitle` remains as an accessible
  route label.
- **Tests:** **82 passing** (74 → 82): validation, dedupe, demo exclusion,
  personalization/fallback, cache/cooldown/quota, stale-cache honesty, follow
  CRUD/dedupe/cap/scoping, following feed and auth. Live smoke: real broad feed
  (20 items), follow → Following → save-to-library → cooldown → unfollow,
  header search → real Discover results, profile menu, notification/mail
  placeholders, Add paper, theme and settings with zero console errors.

### Phase 4d — UI/UX audit + accessibility — ✅ Done (v0.9.1, 2026-11-21)
- Audited **all 11 routes** at **360, 768, 1024 and 1440 px** on an isolated
  test instance (separate DB on port 8002); the live database was untouched.
- No page-level horizontal overflow anywhere. The Kanban board scrolls inside
  its own container by design.
- Fixed the global 64 px avatar leak, the ~200 px tablet masthead (now 109 px
  with a floating search overlay), desktop search-toggle visibility, and rail
  ordering (rail above feed at ≤1080 px).
- Fixed the asset cache-buster to use nanosecond mtimes, so same-second edits
  cannot serve stale CSS/JS.
- Accessibility: skip link, `aria-current`, `aria-busy`, labelled dialogs with
  focus trap/scroll lock/focus return, keyboard table rows, labelled searches,
  live toasts, disabled styling and wrapping metadata.
- Settings now states exactly what leaves the machine (search phrases only) and
  derives the Research Hub URL from the browser.
- **Lighthouse 1.00 accessibility, 1.00 best practices, 1.00 SEO**; zero console
  errors; 82 backend tests and `node --check` pass.

### Phase 4e — Sentinel Layer 1 watchdog — ✅ Done (v0.9.2, 2026-11-24)
- Deterministic, stdlib-only watchdog in `research_hub/sentinel.py`, run
  outside the web process.
- `/healthz` reports service/version/database/disk/uptime only, with
  `Cache-Control: no-store`; no user data, paths or counts.
- Checks: HTTP health, SQLite `quick_check`, disk free, backup freshness and
  verification, expired sessions/cache, log size.
- Automatic actions are limited to: verified backup creation, expired-only
  purge, log rotation, and an **operator-supplied** restart command after 3
  consecutive failures (30-minute cooldown, 2/day cap, no shell).
- Run/incident history lives in `data/sentinel.db`; Settings → System health is
  read-only. No AI calls and no manuscript/user-data transmission.
- Isolated-instance verification: first run WARN (backup created, one cache row
  purged), second run OK; Settings card rendered; 92 tests pass.
- Deployment follow-up: enable the systemd timer on the VPS (see
  `SENTINEL.md`). Layers 2 (nightly tests/restore drill) and 3 (optional
  sanitized AI triage) remain disabled.

### Phase 5 — ORCID portfolio import — ✅ Done (v0.9.3, 2026-11-27)
- Look up a public ORCID record by iD via the ORCID public API; import works
  (title, year, venue, DOI) with explicit user consent.
- Store ORCID iD + source + retrieval date; display "imported from ORCID".
- No OAuth tokens stored; ORCID **login** stays post-beta. Failures show
  "unavailable" — never placeholder publications.
- Tests: mocked ORCID response, dedupe with existing papers, consent required,
  honest failure path.
- **Shipped notes:** `research_hub/orcid.py` normalizes bare iDs, URLs and
  `ORCID:` prefixes, then enforces the ISO 7064 11,2 checksum before any call.
  `POST /api/orcid/import` refuses without `consent: true`, makes one read of
  `pub.orcid.org/v3.0/{iD}/works`, and sends only the iD. Imported works store
  source `orcid` + retrieval time; missing authors stay blank and are never
  inferred. Re-imports link by stable ORCID work key (put-code, else DOI, else
  normalized title+year), then DOI, then exact normalized title+year; ambiguous
  matches and duplicate/untitled summaries are skipped, and demo papers are never
  matched. ORCID rows do not count toward `verified_paper_count()`. 19 new
  tests / **111 total passing**; isolated 8002 smoke imported 6 real public
  works, skipped 1 duplicate/untitled summary, kept verified counts at 0, and
  produced 0 new / 6 linked on re-import without duplicates. **Licence gate:**
  ORCID's Public API terms are **non-commercial** and prohibit continuous
  polling, so this is a user-triggered beta-only integration — review/licence or
  remove it before any revenue-generating launch.

### Phase 6 — Submission workspace (inside Papers & Submissions) — ✅ Done 2026-11-29 (v0.9.5)
- Checklist items derive from stored journal facts (APC, license, review time,
  DOAJ link) + four explicit user tasks; unknowns stay "unknown" and never block
  approval. Known negatives (APC applies, not in DOAJ) are done with a caution
  detail, not a permanent to-do.
- Cover letter template fills only stored metadata (title, authors,
  affiliation, journal name); no invented claims. The authorship/AI-use
  declaration is included only when the author opts in, verbatim.
- Workflow: draft → approved → submitted (manual), with actor + timestamp in
  history; new attempts keep prior packs. Export pack as text or **Print /
  PDF**, which isolates the pack (facts, checklist, cover letter, audit trail,
  attempts) from the rest of the paper page. HAXNO never submits to journals.
- Journal options carry the OpenAlex source type; conferences, workshops and
  repositories are excluded when the type is known. Legacy candidates without a
  type are kept rather than guessed.
- Tests: 10 new tests (125 total) cover no fabricated fields, unknown facts,
  approval gating, submission transition, attempt history, text export,
  auth/cascade and declaration opt-in. Isolated audit: 15 checklist items,
  draft → approved → submitted → new draft, 2 attempts; 360/768/1024/1440 px
  plus dark 1440 with zero overflow and zero console errors, targets ≥24 px,
  contrast 4.8–15.27:1 light / 6.92–13.33:1 dark; print emulation produced only
  the pack across two A4 pages.

### Phase 7 — Multi-user + security (highest risk) — ✅ Done 2026-12-01 (v0.9.6, ahead of schedule)
- Invite-only: admin creates a one-time invite code/link (hashed, expiring);
  invitee sets their own password; **no email sending required**.
- Roles: admin (users/invites/audit) and researcher (own data).
- Add `user_id` scoping to papers, events, documents, recommendations,
  surveys, similarity runs, submissions; every query filtered server-side.
- Admin password reset (no email); user can change own password; other
  sessions revoked.
- Rate-limit login + expensive endpoints; CSRF tokens; Secure cookie flag when
  HTTPS; security headers; audit log for admin actions.
- Data export (JSON/ZIP) and account deletion (with confirmation) for the
  authenticated user.
- Tests: user A cannot read/write/delete user B's data (papers, docs,
  recommendations, surveys, submissions); invite expiry; role enforcement.

**Delivered:** one-time invite codes hashed at rest with a 7-day default expiry
and revocation; invitee-chosen usernames/passwords; registration throttled at
10 attempts/IP/hour. Admin/researcher roles with an admin console for invites,
roles, password resets (generated temporary password or chosen) and the audit
log; the last administrator cannot be demoted or deleted while other accounts
exist. Server-side `user_id` scoping covers papers/events, documents/versions,
extracted text, library items, comparison matrices, similarity runs,
declarations, submission packs, follows, ORCID imports and API usage. Local ZIP
export (`data.json` + every stored version) and password-confirmed deletion
remove the account, rows and files; admin audit rows are retained without
manuscript content. Double-submit CSRF (`rh_csrf` + `X-CSRF-Token`) protects
state-changing API calls; login throttles at 5 failures/15 minutes per
identifier + IP; CSP, XFO `DENY`, nosniff, no-referrer, permissions policy and
HTTPS-only HSTS/Secure cookies are wired. **16 new tests / 141 total passing**
(1 Starlette/httpx deprecation warning). The same release ships the **Evidence
Desk** UI: mineral/tide/coral tokens, split auth, workspace home, sentence-case
navigation, wrapping tabs, a stretched mobile home rail, a 46 px drawer with
open/close labels and Escape focus return, and route-only View Transitions.
Isolated browser audit at 360/768/1024/1440 px in light and dark: zero page-level
overflow, zero console errors, no targets below 24 px, automated contrast
sampling with no text below 3:1, and visible keyboard focus rings. The 360 px
"Your data", System health and mobile drawer states were checked in both
themes. No email is sent: invite codes and temporary passwords are shown once
to the administrator for manual sharing.

**Remaining gate:** deployment. The host, domain, SSH key and free OpenAlex key
are still outstanding; see Phase 9a and §6.

### Phase 9a — Deployment
- Linux VM, non-root service user, SSH keys only, firewall 22/80/443,
  Caddy/Let's Encrypt TLS, systemd restart policy, `.env` outside git.
- Nightly DB backup + offsite copy; **restore drill documented and executed**.
- Enable the Sentinel systemd timer (5-minute checks, verified backups,
  expired-only cleanup, optional bounded restart) and confirm three consecutive
  healthy days.
- Health endpoint, log rotation, uptime check, error alert (free tier).
- Privacy policy + terms drafts (user/legal review — not AI legal advice);
  DPDP Act (India) and GDPR considerations listed.
- Before any revenue-generating launch, review the ORCID Public API licence
  (currently non-commercial) and either obtain permission/licence or remove
  that integration. The free invite-only beta keeps it user-triggered with no
  polling.
- Staging identical to production; smoke test from a clean browser.

**Prep status 2026-12-02:** `deploy/` now has host-agnostic Caddy, systemd, env,
backup/restore and runbook templates, plus a tested stdlib backup tool. Nothing
was deployed: no host, domain, SSH key or certificate exists, no restore drill
has run and no credential was invented. The next step is owner input, then the
runbook in `deploy/README.md`; create the first administrator through an SSH
tunnel before public exposure.

### Beta gate
- ≥3 researchers complete: sign in → create paper → upload doc → verify DOI →
  recommend journals → survey → export data.
- No P1 (data loss, auth bypass, cross-user leak, outage) in the final 72 h.
- Backups verified on 3 consecutive days.

---

## 3. Model routing (all models currently $0 in this environment)

Cost is not the constraint — **context and consistency** are. Use one model per
phase; switch only for a specific capability.

| Work | Model | Rule |
|---|---|---|
| Planning, implementation, tests | `opencode/deepseek-v4.1-flash-free` (current, proven in this repo) | Default. Do not switch mid-task. |
| Long document/consolidation pass | `opencode/longcat-2.5-free` | Only for whole-doc audits; not for code edits. |
| Visual UI verification | `opencode/nemotron-3.5-super-vl-free` | Only when the browser window is actually visible; otherwise DOM checks. |
| Independent security review (P7/P9) | `nvidia/z-ai/glm-5.3-flash` or `nvidia/deepseek-ai/deepseek-v4.1-flash` | Different model family = second opinion; findings only, no rewrites. |

Rules:
- If a model fails the same task twice, switch once — never thrash between
  models (re-reading context costs more than it saves).
- Never use a model for deterministic work: dates, sorting, hashing, test data,
  formatting, arithmetic — write code.
- Model availability/prices can change; verify with the models list at phase
  start, not from memory.

---

## 4. Token-efficiency protocol

1. **One phase = one session.** Start with a 10-line brief: goal, non-goals,
   files, acceptance, test command.
2. **Grep before read.** Never open a large file whole; read 40–80 lines around
   the match. `git diff --stat` instead of full diffs for routine checks.
3. **Tests first.** Write/adjust acceptance tests, then implement until green.
   One test run per batch of 3–6 related edits.
4. **API-level verification, not browser, by default.** Browser only for the
   changed UI, once per phase. No screenshots unless visibly available.
5. **Mock external APIs in tests; one live smoke per phase.** Live runs cost
   OpenAlex budget and tokens.
6. **Cap outputs:** `Select-Object -Last 3`, targeted assertions — never paste
   long logs or full test suites into chat.
7. **Docs at phase end, not continuously.** Append CHANGELOG; update
   PROJECT_STATUS/ARCHITECTURE once.
8. **Checkpoint at ~60% context.** Write a 10-line handoff, commit, start a
   fresh session with the brief.
9. **Subagents only for isolated exploration/test writing.** Architecture,
   migrations and security decisions stay in the main session.
10. **No duplicate live verification.** If tests + one smoke pass, stop.

**Session starter (copy-paste):**

```text
Read PROJECT_STATUS.md and docs/06_launch_plan_30_days.md.
Implement only Phase <N> scope. Non-goals: <...>.
Acceptance: <copy from plan>. Run pytest; update docs; commit as v<X>.
Do not start any later phase.
```

---

## 5. Database & server — what you actually need

### Today (local dev)
**No database server.** SQLite at `data/research_hub.db` is correct. Nothing to
install.

### Beta (5–50 invited researchers, single instance)
**Still no separate DB server.** Use SQLite with:
- WAL mode + `busy_timeout` (concurrent readers, one writer);
- nightly backup via Python's `Connection.backup()` + offsite copy;
- backup before every migration; keep 7 daily + 4 weekly;
- restore drill at Phase 9a.

This is sufficient for a single-process beta. Do not add PostgreSQL
prematurely — it adds ops burden with no beta benefit.

### When PostgreSQL becomes necessary
Only if one of these is true:
- hosting on a PaaS with an **ephemeral filesystem** (SQLite would lose data);
- more than one app instance / horizontal scaling;
- >~50 concurrent writers or strict point-in-time recovery needs.

Migration would be additive: a storage layer already isolates SQL; use
`pg8000` (pure Python, avoids Windows DLL issues) or `psycopg` on Linux, plus a
one-off data copy and tests. Plan ~1–2 days; not in this 27-day window.

### Public URL requires a host (not a DB server)
| Option | Cost | Best for | Risks |
|---|---|---|---|
| Cloudflare Tunnel → your PC | ₹0 | 3–5 testers this week | PC must stay on; no SLA; not public-grade |
| Free VPS (e.g. Oracle Always Free — verify current terms/capacity) | ₹0 compute + domain | invite-only beta ≤50 users | availability/approval, ARM, free-tier policy changes |
| Small paid VPS (2 GB) | ~₹400–800/mo + domain | reliable beta | monthly cost |
| PaaS free tier | ₹0 | demos only | sleep/cold starts, ephemeral disk → forces Postgres |

**Recommendation:** invite-only beta on a free-tier Linux VPS (fallback: small
paid VPS) with **SQLite + Caddy TLS + nightly offsite backups**. Domain ~₹800–
1,200/year; TLS free. Total beta cost: domain only if the free VPS holds,
otherwise ~₹500/mo. Verify provider terms/pricing at signup — they change.

**Email:** not needed for invite-only beta (admin-generated invite links,
admin reset). Open signup later requires transactional email with verified
terms and abuse controls.

**Budget guard for external APIs:** add per-user daily quotas + the Phase 4
cache. Keyless OpenAlex (~$0.10/day shared per IP) supports only tens of runs;
register a free `OPENALEX_API_KEY` (×10) before inviting more than ~5 active
testers. Never auto-register it — you create it.

---

## 6. Risk register

| Risk | Likelihood | Mitigation |
|---|---|---|
| 27 days slips | Medium | Scope cuts above; buffer Dec 11–14; no new features after Dec 10 |
| Multi-user migration breaks isolation | Medium | Write cross-user tests before UI; backup before migration; staging first |
| PDF extraction library fails on this PC | Medium | DOCX/TXT stdlib path first; honest "unavailable" + paste fallback |
| External API budget/rate limits under real users | Medium | SQLite cache, per-user quota, free OpenAlex key, honest 429 message |
| Provider response shape changes | Medium | Adapter tests + fixtures; failures shown, never fabricated |
| Windows dev vs Linux prod differences | Medium | Path/env audit on the Phase 9a staging host; deploy staging by Dec 5, not Dec 14 |
| Security incident during beta | Low–Medium | HTTPS, rate limits, CSRF, isolation tests, audit log, backups, small invite list |
| Legal/privacy gaps (DPDP/GDPR) | Medium | Policy drafts + user/legal review before public signup; beta = invite-only with consent |
| Single developer unavailable | Medium | Handoff docs per phase; tagged releases; restore procedure documented |

---

## 7. Decisions (approved 2026-11-19)

1. **Access model — APPROVED: invite-only beta.** Admin creates one-time invite
   links; no open signup, no email infrastructure. Open signup is post-beta.
2. **Hosting — APPROVED: free-tier Linux VPS.** Fallback: small paid VPS
   (~₹400–800/mo) if free-tier capacity is unavailable.
3. **Domain:** to be decided — custom domain recommended (~₹800–1,200/year);
   a free subdomain is acceptable only for the 3–5-tester smoke phase.
4. **Time budget:** plan assumes ~3–4 focused hours/day.
5. **UI direction — APPROVED: focused scholarly refresh**, not a full redesign
   and not a clone of ResearchGate/WoS/ORCID. Merge Papers+Submissions and
   Literature+Similarity+Originality in the navigation.
6. **ORCID — APPROVED: public profile import now; OAuth login post-beta.**
   Import works by ORCID iD with user consent; no OAuth tokens stored.
   **Licence note:** ORCID's public API terms grant a non-commercial licence
   and prohibit continuous polling; the integration is beta-only and must be
   reviewed/licensed or removed before any revenue-generating launch.
7. **Originality checker — APPROVED: uploaded-library-only.** No web-scale
   plagiarism corpus (paid/licensed) and no claim of global plagiarism detection.
8. **"Human written" — REJECTED as a humanizer/detector-evasion feature.**
   Rewriting AI text to appear human-written misrepresents authorship and
   conflicts with journal AI-disclosure policies. **APPROVED substitute:**
   authorship/AI-use declaration (attestation, timestamped) + deterministic
   writing-quality report (readability, sentence length, passive-voice
   indicators). No automatic rewriting in the beta.
9. **Web of Science — NOT AVAILABLE FREE.** Clarivate API requires an
   institutional entitlement; ORCID + Crossref + OpenAlex are used instead.

### Owner action items (HAXNO)

| By | Action | Why |
|---|---|---|
| **Nov 23** | Create the free-tier VPS account (e.g. Oracle Cloud Free Tier) and confirm a region has capacity. Do **not** expose the app yet. | Free-tier capacity/approval can take days — start early, not Dec 5. |
| **Nov 30** | Buy/choose the domain and confirm DNS access. | TLS + invite links need the final hostname. |
| **Dec 3** | Keep the VPS reachable for setup; add the deploy SSH public key I generate (never send me your password). | Phase 9a deploys over SSH keys only. |
| **Before >5 active testers** | Create a free `OPENALEX_API_KEY` and add it to the server `.env`. | Raises the daily API budget ~10×; I never register keys for you. |

**Status 2026-11-27:** the Nov 23 VPS action is overdue; the domain, SSH key and
OpenAlex key are still pending. Phase 5 shipped locally without them. Phase 9a
cannot start until a host and domain exist; nothing is exposed publicly today.

**Important:** no database server is purchased or installed. SQLite + WAL +
nightly backups on the single VPS is the approved beta architecture.

---

## 8. Definition of done for the whole project (beta)

- All Phase 4a–7 acceptance tests green; no known P1 bugs.
- HTTPS public URL; login rate-limited; Secure/HttpOnly/SameSite cookie; CSRF
  tokens; security headers.
- Cross-user isolation proven by tests; admin invite/reset works.
- Nightly backups + one verified restore; rollback tag + procedure.
- Privacy policy + terms published (reviewed by you/legal).
- Data export + account deletion work.
- Demo data clearly labelled; no fabricated metrics anywhere.
- Uptime/error monitoring active; support contact visible.
- 3–5 researchers onboarded; feedback form live.
