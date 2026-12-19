# CHANGELOG

## 0.14.3 - Quiet ink shell, Phase 1 (2026-12-19)

### Changed
- Replaced four stacked `:root` token layers (Atlas warm, Evidence Desk
  mineral, Interface chalk, shell pass) with one **Quiet ink** token block in
  `style.css`, plus a matching `[data-theme="dark"]` block. Every colour pair
  is verified at WCAG AA (text >= 4.5:1, non-text >= 3:1); old variable names
  (`--bg`, `--brand`, `--accent`, `--panel`, `--line`, ...) remain as aliases
  so existing components keep working.
- Rebuilt the masthead (sticky, 64 px) and the tide side rail: copper active
  rule, 260 px expanded / 72 px collapsed, collapse state persisted in
  `localStorage` (`rh_rail_collapsed`), mobile drawer below 768 px.
- Buttons are teal primary / ghost secondary / danger with hover, active and
  disabled states. Base buttons and rail rows are 44 px; the compact
  `.btn-mini` row action stays 30 px, above the WCAG 2.5.8 AA 24 px floor.
- Focus rings now use the `--focus` / `--focus-on-dark` tokens everywhere
  instead of ad-hoc brand colours.
- Removed the hardcoded `127.0.0.1:8501` and `127.0.0.1:8000/docs` Command
  Center links from the Services card; it now only reports the current origin.

### Added
- `docs/design/shell-v4/DESIGN_CONCEPT.md` — approved Quiet ink specification
  (tokens, typography, shell anatomy, component grammar, states, responsive
  matrix, accessibility, reject list).
- `docs/design/shell-v4/UI_ANALYSIS.md` — reference-product research with
  borrow/reject rationale.
- `docs/design/shell-v3/DIRECTIONS.md` and `HANDOFF.md` — the three candidate
  directions and the handoff that produced decision D-200.

### Verified
- `python -m pytest -q`: 299 passed, 1 skipped (2:30).
- `node --check research_hub/static/app.js` and `signin.js`: clean.
- Zero `localhost` / `127.0.0.1` / `0.0.0.0` references in
  `research_hub/static/`.
- Browser QA at 360 / 768 / 1024 / 1280: shell renders, no console errors.
- Independent code review and accessibility verification both signed off
  after fixes (`.handoff/agents/`).

### Not in this release
- Page-level screens (feed, portfolio, papers, documents) still use the
  previous row grammar; adopting it is Phase 2.
- Command palette (`Ctrl+K`) and a visible dark-theme toggle are deferred.

## 0.14.2 - Restore the Research Hub shell (2026-12-16)

### Fixed
- `a860510` had replaced `index.html` with the owner-portal header and dropped
  the `/static/app.js` include plus the controls `app.js` wires on startup
  (`#themeToggle`, `#globalSearchForm`, `#addPaperBtn`, `#notifBtn`,
  `#searchToggle`, `#settingsBtn`). `/` rendered an empty shell and the SPA
  never booted. Restored the last known-good shell from `3a61ffb`, repaired its
  corrupted characters, updated the favicon, restored the announcement banner
  and pointed the Command Center menu item at `/admin/command-center`.
- Added `tests/test_home_shell.py`: script tag, startup control IDs, duplicate
  IDs, UTF-8 sanity, banner placement and `app.js` availability, so an
  API-only green suite cannot hide a dead home page again.
- The Command Center menu item is now admin-only, and `scripts/record_check.py`
  records the shell and sign-in tests plus `signin.js` syntax.

### Verified
- `python -m pytest -q`: 299 passed, 1 skipped (2:39).
- Browser QA: `/` renders Research Home signed in as the demo owner; `/signin`
  and `/admin` still work.

## 0.14.1 - Render demo fix and standalone sign-in (2026-12-16)

### Fixed
- **Render start command**: the live service was running `api.main:app` (the
  Command Center API), so `/`, `/signin` and `/healthz` returned
  `{"detail":"Not Found"}`. Added `render.yaml` pinning
  `uvicorn research_hub.app:app --host 0.0.0.0 --port $PORT`, with `/healthz`
  as the health check.
- **`/signin` route**: FastAPI now serves the rebuilt sign-in page, with
  versioned `signin.css` / `signin.js` assets.
- **Sign-in page**: replaced the malformed prototype (duplicate body, form and
  IDs, missing stylesheet) with a responsive split layout adapted from the
  reference: gradient panel, floating labels, Log in / Create account tabs and
  password visibility toggles, using the Atlas navy/blue/teal tokens.
- **First-run setup**: the sign-in page creates the owner account when no
  accounts exist, then redirects to `/admin`.
- **Setup hardening**: optional `RH_SETUP_TOKEN`; when set, `/api/auth/setup`
  requires the matching `X-Setup-Token` header.
- **Admin gates**: unauthenticated `/admin` and `/admin/command-center` link to
  `/signin?next=...` instead of only the Research Hub.
- Updated the stale `test_sentinel` service-name assertion to `researca`.

### Verified
- `python -m pytest -q`: full suite green (see commit evidence).
- Lighthouse on `/signin`: Accessibility 100, Best Practices 100, SEO 100.
- Browser QA: owner setup, logout, log-in and `/admin` redirect work; light and
  dark themes render correctly at desktop width.

## Unreleased - handoff channel + Phase 9a prep

### Added
- **`HANDOFF.md`** + **`scripts/handoff.py`** (stdlib only): the Freebuff/opencode
  channel made explicit instead of prose-only. The board carries the round, the pen,
  the current task, waiting-on, review findings and an append-only log; the CLI is the
  only writer, and `status --as <agent>` exits 1 when the other agent holds the pen.
  Commands: `status`, `handover`, `note`, `finding`, `resolve`.
- **`tests/test_handoff.py`**: handover/round bump, note, finding add + pipe escaping,
  resolve, the pen guard and the missing-finding error, all on temp boards.

- **`scripts/relay.py`** (stdlib only): automatic failover, so a dead worker does not
  strand the round. It reads the board, tries the assigned worker, and classifies the
  outcome — `ok` (pen goes to the reviewer), `limit` (quota/rate/429/credits → pen goes
  to the other agent), `unavailable` (launcher missing or incompatible), `error` (retry
  with cooldown/attempt caps). A silent pen holder past `--stall-minutes` is treated as
  stalled and taken over. Kill switch `.handoff/PAUSE`; runtime state, log and wake card
  live in `.handoff/` (git-ignored). Exit codes: 0 idle, 2 error, 3 human needed,
  4 failover happened.
- **`scripts/relay_task.ps1`**: keeps the relay running (`install`, `status`, `run`,
  `uninstall`) — a Startup shortcut plus a windowless `relay.py --loop` cycle every
  15 minutes, with its pid in `.handoff/loop.pid` so uninstall stops exactly that
  process. A Task Scheduler entry was tried first and stayed `Queued` without ever
  launching (verified), so it was dropped; `install` also clears it if present.
- **opencode launcher repaired**: `npx opencode-ai` had only ever produced a 479-byte
  stub, because npm's install-scripts allowlist skipped its postinstall — which is why
  the exe reported itself as "not compatible with the version of Windows".
  `npm install -g opencode-ai --allow-scripts=opencode-ai` installs the real binary
  (1.19.6, `opencode run <message>`), which is now the relay's default launcher.
- **`tests/test_relay.py`** (19 tests): classification (limits vs plain failures vs an
  incompatible binary that still exits 0 vs an expired Freebuff login), clean-run
  handover, limit failover + finding, unavailable launcher, stall takeover,
  no-fallback parking, cooldown, pause switch, dry run, `{prompt_file}` round trip,
  the owner-review exemption (verb must be the task's first word), a deployment
  task that merely mentions `verify` staying parked, and the no-double-handover
  guard, all on temp boards and fake launchers.
- **`scripts/freebuff_driver.py`** (stdlib only): drives the official interactive
  Freebuff CLI 0.2.38, which has no headless or initial-prompt flag. It starts the
  real CLI, waits for its input prompt, sends one task from a UTF-8 `{prompt_file}`
  (avoiding Windows command-line length and quoting), and treats the last assistant
  turn in Freebuff's own `chat-messages.json` with `isComplete: true` as done,
  but only when it also records a non-null `completionTime` and `run-state.json`
  is not an error; an interrupted session is reported as unfinished, not as
  work done. Signed-out, interrupted, limited, crashed and timed-out runs return
  non-zero; no result is invented. `tests/test_freebuff_driver.py` pins the
  screen cleaning, prompt normalization, completion parser, interruption
  marker, run-state error, chat-path and launcher rules. Freebuff's free
  allowance is **limited** (observed 5 free hours/day in limited mode), not
  unlimited, and `freebuff login` stays a manual browser step.
- **Relay**: `{prompt_file}` support, an owner-review exemption (a
  review/verify/audit task may run while its phase waits on the owner), a post-run
  board re-read that leaves a worker's own handover intact (no double round
  advance), and `not signed in` / `not found on path` classified as unavailable.
  Full suite: **211 passed**, 1 existing Starlette/httpx deprecation warning.

### Branding (2026-12-04)
- **Veriloquy rejected by the owner** as a poor fit for the research website; the
  2026-12-01 approval is superseded. Added `branding/NAMING_AUDIT.md` with the
  replacement search: `.com` is saturated for almost every natural candidate;
  shortlist **Evidencefold** (recommended fresh name), **HAXNO Labs** (fallback),
  Archivefold and Ecdotics. No domain, trademark or company was bought, reserved
  or cleared. Updated `branding/README.md`, `COMPANY_SITE_PLAN.md`,
  `PROJECT_STATUS.md` and `README.md`; the Folded V mark and the Veriloquy assets
  are on hold.

### Naming evidence + owner selection (2026-12-04)
- **Added `branding/NAMING_DECISION_MEMO.md`** with dated registry, USPTO, UKIPO,
  Companies House and namespace checks for Evidencefold, HAXNO Labs and
  Witnessfold. Corrected the second pass's `haxno.com` record to the current
  2026-10-22 DropCatch.com 454 LLC registration with NameBright nameservers and
  a HugeDomains listing; verified HAXNO CRYPTO's 36.6K+ followers and the
  haxNode warez/uBlock badware entry, and marked the Telegram "paid courses"
  detail unverified. Recorded Witnessfold's UKIPO phonetic neighbour **THE DARK
  PICTURES WINTERFOLD** in classes 9/41/42.
- **Owner selection:** parent/studio-only scope; **Evidencefold** taken forward
  for a professional trademark search and registrar checkout only. No domain,
  trademark or company was bought, reserved or cleared.
- **Owner follow-up:** requested a quote-request pack for 2–3 firms/attorneys and
  decided on **no registrar spend yet**. Added
  `branding/SEARCH_QUOTE_REQUEST.md` and `branding/SEARCH_SCOPE_EXTERNAL.md`; no
  firm has been engaged, no fee agreed and nothing filed or purchased.

### Zero-spend finalization + owner deferral (2026-12-04)
- **Owner deferral:** keep Evidencefold as the working parent/studio name but
  defer all name execution — professional search, domain, logo and registrar
  spend — until the Research Hub and other in-hand projects are finalized and
  generating revenue. Branding will be funded from project earnings. The quote
  pack is on hold and has not been sent.
- **Local restore rehearsal:** ran `deploy/backup.py` backup → verify → restore
  on a copy of the live database (6 papers, 1 user, 0 documents) and on a
  synthetic document. `quick_check` was `ok`; database and file counts matched;
  SHA-256 digests matched. This is a local rehearsal; the production VPS restore
  drill is still pending.
- **Added `docs/07_zero_spend_finalization.md`** with the zero-spend beta path
  (free-tier host + free subdomain/tunnel, no parent domain), the finalization
  checklist, the revenue gate and the branding release gate.
- **First revenue track:** the owner chose the **Research Hub paid
  pilot/onboarding service** after the free beta. Added
  `docs/08_paid_pilot_readiness.md` with the scope, preconditions, ORCID
  commercial-licence gate, pricing/invoicing approach and zero-spend checklist.
  No price, customer, contract, billing or spend exists.

### Paid-pilot readiness pack + ORCID paid-mode guard (2026-12-04)
- **ORCID paid-mode guard:** `RH_PAID_MODE=1` now refuses
  `POST /api/orcid/import` with an honest 403 before consent or any network
  call; `/api/portfolio` reports `orcid_import_enabled` plus the reason, and the
  Portfolio disables the import button. `RH_PAID_MODE=0` is the free-beta
  default. New tests cover the refusal with no provider call, the portfolio
  state and env parsing.
- **Readiness pack drafts** in `docs/pilot/`: agreement outline, privacy-notice
  outline, onboarding guide, feedback form and invoice template. All are marked
  drafts for owner/legal/CA review; they are not legal, tax or financial advice.
- Updated `docs/08_paid_pilot_readiness.md`, `docs/07_zero_spend_finalization.md`,
  `deploy/README.md`, `.env.example` and `deploy/haxno.env.example`. No price,
  customer, contract, billing or spend exists.

### Free-beta onboarding pack + rollback rehearsal (2026-12-07)
- **`docs/beta/`**: invite message, tester guide, beta feedback form and a
  launch/rollback checklist for the free invite-only beta. All drafts; no host
  or tester exists and no launch date is promised.
- **Local rollback rehearsal:** archive A was restored after a later change
  reverted the changed demo record, counts matched (6 papers / 1 user) and
  `quick_check` was `ok`. Documented in `deploy/README.md`; the production
  rollback test is still pending.
- Updated the zero-spend checklist and status. No spend.

### Deployment prep (Phase 9a, templates only — not executed)
- **`deploy/`** (host-agnostic): Caddy HTTPS reverse proxy, Caddy env template,
  server `.env` template, systemd units for the app/Sentinel/Ops, Sentinel and
  nightly-backup timers, a Caddy drop-in, a narrow optional sudoers rule, and a
  full runbook. The app stays on `127.0.0.1:8001`; no host, domain, SSH key,
  certificate, credential or provider is assumed.
- **`deploy/backup.py`** (stdlib only): consistent SQLite snapshot plus every
  uploaded document in one `.tar.gz`, with a SHA-256 manifest, `quick_check`
  verification, safe extraction, optional offsite copy to a mounted directory,
  and retention pruning of only `haxno-backup-*.tar.gz`. It never includes
  `.env`, logs, caches or the Ops/Sentinel databases.
- **`tests/test_deploy_backup.py`** and **`tests/test_deploy_templates.py`**:
  backup/verify/restore round trip, digest and archive-tamper rejection, non-empty
  restore guard, pruning, offsite copy, CLI errors, plus template checks for
  loopback binding, hardening, opt-in restart, placeholders and secret-free env.
- **Honest state:** Phase 9a is still blocked on the owner's VPS, domain,
  deployment SSH key and free OpenAlex key. No TLS certificate has been issued,
  no server was touched and no restore drill was run.

### Changed
- `AGENTS.md` handoff section now documents the board and the commands both agents run
  at the start and end of every turn; `README.md` folder map mentions `handoff.py`,
  the relay and `deploy/`.

### Fixed
- **Freebuff completion false positive**: the driver scanned the whole terminal
  for generic words such as "rate limit" (including text from the agent's own
  review) and closed the session. It now requires a non-null `completionTime`
  and a non-error `run-state.json`; `isComplete` alone is not success. Tests
  cover the `[response interrupted]` marker and the CLI's run-state error.
- **Deploy review findings**: the restore drill now creates a temp directory
  owned by `haxno` (the previous `mktemp -d` was 700 owned by the admin, so the
  restore failed), the restore-drill and live-restore blocks start in `$APP_DIR`,
  the dead `ALLOW_PAID_PROVIDERS` switch is gone from the templates and docs, and
  backup archives are chmod 600 with the backup directory 700.
- **Owner-review exemption tightened**: the relay used to let any task containing
  "review", "verify" or "audit" run while the round waited on the owner. A real
  deployment task that merely mentioned `systemd-analyze verify` could therefore
  start without the missing VPS, domain and keys. The verb must now be the task's
  **first word**; other owner-blocked tasks stay parked. Tests cover both the
  exemption and a deployment task that only mentions verify.
- Full suite: **220 passed, 1 skipped** (POSIX-only permission test), 1 existing
  Starlette/httpx deprecation warning.

## v0.10.0 - 2026-12-01 - Ops Desk (multi-agent monitoring)

### Added
- **Ops Desk package** (`ops/`, stdlib only, version 0.1.0): a deterministic
  master agent plus four narrow sub-agents, a CLI (`python -m ops`), SQLite
  incident/run/notification/audit state in `data/ops.db`, and JSON/Markdown
  reports. The desk runs outside the web process and never imports `requests`,
  `httpx` or native packages.
- **Sentinel sub-agent**: wraps the existing `research_hub.sentinel.run_check`
  so the only self-heal actions remain verified backup, expired-session/cache
  purge, log rotation and a bounded operator-supplied restart. A successful
  first backup is recorded as an action, not kept as an open warning.
- **Flow sub-agent**: synthetic public and authenticated journey against the
  real app - SPA shell, static assets, `/healthz`, public auth state, monitor
  login, `/api/summary`, `/api/papers`, sentinel status, CSRF logout and
  latency budgets. Read-only; it never creates or edits research data.
- **Security sub-agent**: defensive, origin-locked header/cookie/CSP checks,
  unauthenticated API boundary, researcher/admin boundary, CSRF canary,
  sensitive-file exposure, TLS certificate expiry and Python runtime. No
  fuzzing, exploitation, brute force or third-party scanning.
- **Data-guard sub-agent**: read-only schema, `PRAGMA foreign_key_check`,
  orphan-row queries, newest-backup `quick_check` and recent log traceback
  counts.
- **Master decisions**: fingerprint dedupe, open/update/escalate/reopen,
  auto-resolve after two healthy checks, severity threshold and re-notify
  window, daily digest, resolution notices and audit rows.
- **Notifications**: local JSONL fallback by default; opt-in free ntfy,
  Telegram and webhook adapters. External failures are mirrored locally.
- **Optional AI triage**: off by default, high/critical open/escalate/reopen
  only, hard-capped, cached, advisory-only, using the existing free-provider
  router with no paid fallback.
- **CLI**: `check`, `loop`, `status`, `incidents`, `ack`, `resolve`, `report`,
  `notify-test`, `prune`, `config`; ASCII-safe JSON output; exit codes 0/1/2.
- **Docs/config**: `OPS_DESK.md`, `ops/config.example.json`, Ops variables in
  `.env.example`, and a git-ignore for `ops/config.json` and `data/ops/`.
- **Tests**: 20 Ops tests with temporary databases and a local fake HTTP
  server; suite total **161 passed, 1 warning**.

### Changed
- `research_hub.sentinel.run_check` accepts an optional `app_log` path so the
  Ops wrapper rotates the same log the app writes; existing defaults and the
  Sentinel CLI/API are unchanged.
- Research Hub version bumped to `0.10.0`; README, architecture and changelog
  describe the new operations layer.

### Verified
- `pytest tests/test_ops.py -q`: **20 passed**.
- `pytest -q`: **161 passed, 1 warning** (existing Starlette/httpx deprecation).
- `python -m ops config --json`: no secrets exposed.
- Isolated live smoke against the real app on loopback port 8017 with a
  throwaway database and a dedicated researcher monitor account: flow (11
  checks), security (16 checks incl. login/role/CSRF) and data guard (5 checks)
  passed; Sentinel performed its verified first backup with no open incident.
- `python -m compileall -q ops research_hub/sentinel.py`: clean.

### Notes
- Restart remains off by default and requires both `RH_OPS_ALLOW_RESTART=true`
  and a tested `RH_RESTART_CMD`; do not run standalone Sentinel and the Ops
  Sentinel schedule together without accounting for duplicate restarts.
- AI triage is disabled by default; free tiers are not unlimited and can change.
- No public deployment is included: the VPS, domain, SSH key and free OpenAlex
  key are still owner inputs. Branding and the company showcase site are not
  part of this release.

## v0.9.6 — 2026-12-01 — Multi-user security + Evidence Desk UI (Phase 7)

### Added
- **Invite-only accounts**: an administrator creates one-time invite codes
  (hashed at rest, 7-day default expiry, revocable); the invitee sets their own
  username and password. Registration is throttled at 10 attempts per IP per
  hour. No email is sent — the code is shown once to the admin for manual
  sharing.
- **Roles and admin console**: admin/researcher roles; the administrator can
  create or revoke invites, promote/demote accounts, reset a password (generated
  one-time temporary password or chosen), and read the admin audit log. The last
  administrator cannot be demoted or deleted while other accounts exist.
- **Per-user isolation**: papers and lifecycle events, documents and versions,
  extracted text, library items, comparison matrices, similarity runs,
  declarations, submission packs, follows, ORCID imports and API usage are
  scoped by the signed-in user server-side. Cross-user reads and writes are
  refused; no account sees another account's rows.
- **Account data controls**: a signed-in ZIP export built locally (`data.json`
  plus every stored document version) and password-confirmed deletion that
  removes the account, its rows and its stored files. Admin audit entries are
  retained as security records and contain no manuscript content.
- **Security middleware**: double-submit CSRF (`rh_csrf` cookie plus
  `X-CSRF-Token`) on state-changing API calls; login throttling at 5 failures
  per 15 minutes per identifier + IP; CSP, `X-Frame-Options: DENY`, nosniff,
  no-referrer and a permissions policy; HSTS and Secure cookies when the request
  is HTTPS.
- **Evidence Desk UI refresh**: the Codex redesign is now the active theme —
  mineral/tide/coral palette (teal `#0F626B`, coral `#C76B4D`, tide rail
  `#15313A`), split auth page, workspace home, icon navigation, system-UI
  controls with Cambria reading titles, sentence-case labels and responsive
  tables. Earlier Atlas layers remain in the stylesheet; Evidence Desk is active
  last because shared network, pack and print styles still depend on them.

### Changed
- **In-app transitions**: View Transitions run only for in-app route changes,
  are skipped on initial sign-in and under reduced motion, and aborted
  transitions no longer surface unhandled rejections.
- **Mobile shell**: section tabs wrap at ≤700 px; the home rail becomes a
  stretched single-column stack, removing the 505 px min-content overflow; the
  drawer uses 46 px targets, exposes open/close labels, closes on Escape and
  returns focus to the menu button.
- **Copy**: page titles and navigation use sentence case ("Research home",
  "Papers & submissions", "Literature & integrity", "Journal finder").

### Verified
- **16 new Phase 7 tests; 141 total passing** (1 Starlette/httpx deprecation
  warning); `node --check research_hub/static/app.js` passes.
- Isolated browser audit at 360/768/1024/1440 px in light and dark: zero
  page-level overflow, zero console errors, no interactive targets below 24 px,
  and automated contrast sampling found no text below 3:1. Keyboard focus rings
  were visible on every tabbed control; mobile drawer open/close/Escape was
  exercised; auth, home, admin, settings, literature, journals and papers
  screens were reviewed.
- The "Your data" export/delete card and the read-only System health card were
  checked at 360 px in both themes.

### Notes
- Implementation and local verification are complete. Deployment (TLS, VPS,
  domain, SSH key and a free OpenAlex key before more than five testers) is
  still required before real users are invited.
- No email is sent: invite codes and temporary passwords must be shared by the
  administrator out of band.

## v0.9.5 — 2026-11-29 — Submission workspace (Phase 6)

### Added
- **Submission pack on each paper**: a per-journal checklist built from stored
  DOAJ/OpenAlex facts plus four explicit author tasks. Unknown provider facts
  stay `unknown` and never block approval; known negatives (APC applies, not in
  DOAJ) are `done` with a caution detail rather than a permanent to-do.
- **Stored-metadata cover letter**: title, authors, journal and the signed-in
  profile's affiliation/email/display name only, plus an optional verbatim
  authorship/AI-use declaration. No novelty, fit or acceptance claims.
- **Draft → approved → submitted** workflow with signed-in actor and timestamp.
  Approval is blocked only by required `todo` items; submission is recorded
  manually and moves a pre-submission paper to `submitted`.
- **New attempt** starts a fresh draft while prior packs stay in history; saves,
  approvals and submissions append to the paper event log.
- **Exports**: server-generated plain-text pack, plus a **Print / PDF** action
  that isolates the pack (facts, checklist, cover letter, audit trail and
  attempt history) and hides the rest of the paper page.
- **Journal options** carry the OpenAlex source type; conferences, workshops and
  repositories are excluded when the type is known. Legacy candidates without a
  type are kept rather than guessed.

### Honesty
- Checklist unknowns remain unknown; only explicit required tasks gate approval.
- The declaration is opt-in per pack and recorded as such.
- HAXNO never submits to journals; the author submits through the journal's own
  portal.

### Verified
- **10 new Phase 6 tests; 125 total passing**;
  `node --check research_hub/static/app.js` passes.
- Isolated audit: 15 checklist items; workflow draft → approved → submitted →
  new draft; 2 attempts in history; export state checks; zero console errors.
- Browser audit at 360/768/1024/1440 px plus dark 1440: zero horizontal
  overflow; interactive targets ≥24 px; contrast light 4.8–15.27:1, dark
  6.92–13.33:1.
- Print emulation at 794 px: only `#submissionPack` renders, the cover-letter
  textarea is replaced by static text, history is expanded, and the pack spans
  two A4 pages without clipping.

## v0.9.4 — 2026-11-29 — Atlas design system + citation network

### Added
- **Atlas design system is now the live UI**: warm-paper light tokens
  (`--bg #F3EBDD`, `--panel #FBF6EC`, `--ink #16202C`, `--brand #173A5E`,
  `--accent #B5653A`) as the default theme, plus a deep-navy dark theme.
  Reading Room serif titles, Lumen spacing/motion discipline, restyled
  masthead, search, auth panel, toasts, buttons, avatars and brand
  SVG/favicon.
- **Citation Network tab** in Literature & Integrity: for a selected verified
  paper, builds a one-hop graph from **stored OpenAlex references** plus
  **OpenAlex citing works** (`/works?filter=cites:{id}`). Up to 25 citing works
  are shown of the provider-reported total. The API returns `seed`, `nodes`,
  `edges`, `references`, `citing`, `counts`, `sections`, `status`, `errors`,
  `cached`, `retrieved_at`, `limits` and `notes`.
- **`GET /api/papers/{paper_id}/network`** and
  `literature.network(user_id, paper_id, limit=25)` with a 24-hour cache
  (`openalex_citing`) and the existing 30/provider/user/day quota.
- **Typed edges only**: `cited` (seed cites connected work, dashed copper) and
  `cites` (connected work cites seed, solid navy). Shared keywords are never
  drawn as citation edges.
- **Graph UI**: synchronized list selection, keyboard activation and focus
  restoration, focus dimming, detail panel with relationship / DOI / OpenAlex
  ID / source / retrieval date, dense-graph label policy (>16 nodes shows the
  seed caption and selected-node label only), short `W…` OpenAlex IDs, capped
  scrolling list (640 px desktop, 440 px ≤940, 60vh ≤640), and mobile order
  graph → detail → list.

### Honesty
- One hop only; node size reflects degree in this view, not a citation count.
- References without an OpenAlex ID remain listed with `linked: false` and no
  graph edge.
- Partial/empty/unavailable states are labelled; provider counts are shown as
  reported, not as verified totals.

### Verified
- **4 new network tests; 115 total passing**;
  `node --check research_hub/static/app.js` passes.
- Isolated audit on real DOI `10.1038/nature14539`: Crossref/OpenAlex
  verification OK, 25 stored references, 25 of 106,309 citing works,
  **51 nodes / 50 edges**.
- Browser audit at true 360/768/1024/1440 px plus dark 1440: zero horizontal
  overflow, zero console errors. Lighthouse **1.0 accessibility / 1.0 best
  practices / 1.0 SEO**. Contrast: light lowest 5.1:1, dark lowest 6.92:1.
- Fixed during audit: graph card stretching to list height, invisible seed
  label over converging edges (moved to a caption), unlinked references
  rendered as non-interactive rows, focus lost after keyboard activation, list
  scroll reset, and mobile detail placement.

### Docs
- `docs/design/DESIGN_DIRECTIONS.md` records the Atlas decision and the
  five-direction lab; `docs/COMPETITIVE_ANALYSIS_GOOGLE_2026.md` records the
  Google Deep Review / PaperOrchestra comparison and the "verified by
  construction" positioning.

## v0.9.3 — 2026-11-27 — ORCID public-record import

### Added
- **ORCID public-record import** (`research_hub/orcid.py`): looks up a public
  ORCID record through the read-only public API v3.0
  (`pub.orcid.org/v3.0/{iD}/works`) and imports work summaries with source
  `orcid` plus the retrieval timestamp. Only the ORCID iD is transmitted; no
  OAuth flow, password, token or private record data is involved.
- **Strict iD validation**: accepts bare iDs, URLs, `ORCID:` prefixes, spaces
  and lowercase `x`, then enforces the ISO 7064 11,2 checksum. A typo is
  rejected instead of silently pointing at another researcher.
- **Consent-gated API**: `POST /api/orcid/import` requires `consent: true`;
  without it the request is refused before any provider call. A failed fetch
  is stored as an honest `error` import row and returned as HTTP 502
  ("ORCID unavailable") — never replaced with placeholder publications.
- **Portfolio import flow**: ORCID iD badge, last-import metadata, a consent
  dialog that states exactly what will be stored and what is transmitted, a
  disabled-until-consent Import button, ORCID badges on imported publications,
  and a dedicated ORCID source block on the paper detail page.
- **Provenance, not verification**: ORCID metadata is stored in
  `paper_sources` as `orcid`; `verified_paper_count()` and the verified
  citations total now count only `crossref`/`openalex`, so an ORCID import can
  never inflate independent verification.
- **Safe linking**: a re-import maps each stable ORCID work key (put-code,
  else DOI, else normalized title+year) to the same paper. Existing real
  papers are linked by work key, then DOI, then exact normalized title+year;
  ambiguous title matches are skipped rather than guessed. Demo papers are
  never matched or linked.

### Safety
- ORCID work summaries often omit authors; imported author fields stay blank
  and the UI says they were **not provided, never inferred**. Notes record the
  ORCID iD, work type and retrieval time.
- No OAuth token, ORCID password or private ORCID data is stored. ORCID
  **login** remains post-beta.
- ORCID's Public API terms grant a **non-commercial** licence and prohibit
  continuous polling. The integration is user-triggered (one request per
  consent), is offered only in the free invite-only beta, and is recorded in
  `DATA_SOURCES.md` as requiring review/permission or removal before any
  revenue-generating launch.
- Demo isolation and `paper_sources` cleanup are enforced; deleting an
  imported paper cascades its ORCID mapping.

### Verified
- **19 new ORCID tests** (`tests/test_orcid.py`) and **111 total passing**;
  `node --check research_hub/static/app.js` passes.
- Isolated 8002 smoke against a public ORCID record: consent button gated,
  dialog focus/`aria-modal`/Escape-return verified, **6 works created**, **1
  duplicate/untitled summary skipped**, blank authors preserved, verified
  counts stayed at **0** with citations "Data unavailable", and a re-import
  produced **0 new / 6 linked** with no duplicates. Demo records were never
  touched. No console errors. Portfolio and dialog checked at
  360/768/1024/1440 px with no page-level overflow (dialog 328 px at 360 px).
- Test-only imported records were deleted from the isolated audit database
  afterwards; the live 8001 database was not touched by this phase yet.

## v0.9.2 — 2026-11-24 — Sentinel Layer 1 watchdog

### Added
- **Sentinel Layer 1** (`research_hub/sentinel.py`): a free, stdlib-only
  operations watchdog that runs outside the web process. It checks the service
  over HTTP, runs SQLite `PRAGMA quick_check` read-only, warns on low disk
  space, verifies backup freshness, deletes **only expired** sessions and
  search-cache rows, and rotates the application log past a size limit.
- **Verified backups**: missing/stale backups are created with `sqlite3`
  `.backup()` into `data/backups/research_hub_<UTC>.db` and verified with
  `quick_check`. Old backups are never deleted automatically.
- **Bounded restart**: an operator-supplied JSON command can restart the
  service after **3 consecutive** health failures, with a **30-minute
  cooldown** and **2 restarts/day** cap. The command is never run through a
  shell. With no command configured, failures are reported for a human.
- **`GET /healthz`**: unauthenticated, `Cache-Control: no-store`, returns only
  service status, version, database check, disk free space, uptime and time.
  No user data, paths, tokens or counts. Returns 503 when degraded.
- **`GET /api/sentinel/status`** (authenticated) and a read-only
  **Settings → System health** card showing the last run, disk free, latest
  backup age, recent incidents/actions and the exact command to run.
- **`SENTINEL.md`**: safety contract, checks, CLI, configuration, systemd
  timer and Windows Task Scheduler examples, privacy and Layers 2/3 plan.
- **`RH_RESTART_CMD`** (plus all `RH_SENTINEL_*` settings) documented in
  `.env.example`; `core.config` loads `.env` before Sentinel starts.
- **10 Sentinel tests** (`tests/test_sentinel.py`): health endpoint contract,
  auth requirement, pre-first-run status, expired-only purge, honest cleanup
  failure on an uninitialised database, verified backup, restart
  threshold/cooldown/cap, healthy run actions, one restart per failure streak,
  and cooldown after a failed restart.

### Safety
- Sentinel never edits code, configuration, schema, papers, documents, users
  or notes; never deletes real research data or old backups; never calls an AI
  provider; never transmits manuscripts, emails, names or tokens; and never
  auto-deploys or applies patches.
- The Settings panel is read-only — it cannot trigger a check or a restart
  from the browser.
- Sentinel state is stored separately in `data/sentinel.db`.

### Verified
- Isolated-instance CLI run: first run **WARN** (created and verified a
  backup, purged one expired cache row), second run **OK**; Settings card
  rendered with incidents and zero console errors.
- Full suite **92 passed**; `node --check research_hub/static/app.js` passes.
- First live run on 8001: DB quick check OK, verified backup created, 5 expired
  cache rows purged; second run **OK**. Live research data was not touched
  beyond expired cache rows.
- Layer 1 scheduling on the production VPS is not installed yet; Layers 2/3
  remain disabled.

## v0.9.1 — 2026-11-21 — UI/UX audit + accessibility hardening

### Fixed
- **Masthead avatar size**: the portfolio's 64 px avatar rule leaked into the
  global `.avatar` class, making the header avatar 64 px and pushing the profile
  control out of shape. The portfolio rule is now scoped to `.p-identity .avatar`;
  header avatars are 32 px and the profile-dropdown avatar is 38 px.
- **Tablet header height**: at 800 px the masthead was ~200 px tall because the
  search field occupied a second row while sticky. Search now collapses to a
  toggle and opens as a floating overlay, bringing the header to **109 px**.
- **Desktop-only search toggle**: the toggle was still visible at desktop width
  because `.masthead .icon-btn` outranked `.search-toggle`. It now appears only
  at ≤1040 px.
- **Home rail order**: on ≤1080 px the workspace/deadline rail now appears above
  the feed instead of after every card.
- **Asset cache-buster**: the version query used whole-second mtimes, so two
  edits in the same second could reuse a stale CSS/JS URL. It now uses
  nanosecond mtimes, so every edit invalidates the browser cache.
- **Settings truthfulness**: the privacy card claimed "nothing leaves this
  machine" even though discovery sends search phrases to public metadata
  providers. It now states exactly what is sent (search phrase only), what is
  stored locally, and that no analytics/ad scripts are loaded. The Research Hub
  service URL is detected from the browser instead of hard-coded to port 8001.

### Accessibility
- Skip-to-content link and visible `:focus-visible` treatment on main content.
- `aria-current="page"` on the active primary nav item and Settings gear.
- `aria-busy` on the routed view while pages load.
- Modals now use `role="dialog"`, `aria-modal`, a labelled heading, initial
  focus, a Tab focus trap, body scroll lock, Escape to close, and focus
  restoration to the trigger.
- Clickable table rows are keyboard-operable (`role="link"`, `tabindex="0"`,
  Enter/Space) on the portfolio, papers and documents tables.
- Search inputs in Papers, Documents, Discover, Library and Compare have
  explicit accessible names.
- Toast region is a polite live region; notification/mail buttons declare
  `aria-haspopup="dialog"`.
- Disabled buttons and inputs have a visible disabled style.
- Long DOIs, URLs and author strings wrap instead of widening cards.
- Rail "Open →" links meet the 24 px touch-target minimum.
- Added a truthful meta description.

### Verified
- Responsive audit of **all 11 routes** at **360, 768, 1024 and 1440 px** using
  an isolated test instance (port 8002, separate DB): no page-level horizontal
  overflow; nav menu, search overlay and profile dropdown stay inside the
  viewport.
- **Lighthouse 1.00 accessibility, 1.00 best practices, 1.00 SEO** on Research
  Home after fixes; zero console errors.
- 82 backend tests still pass; `node --check` passes.
- The live 8001 database was never used for destructive audit steps.

## v0.9.0 — 2026-11-20 — Research Home feed + private follows (Phase 4c)

### Added
- **Research Home** replaces the Dashboard as the landing page. It shows a
  Google Scholar / ResearchGate-style feed of recent works, built only from
  **OpenAlex open metadata (CC0)** — Google Scholar and ResearchGate are not
  scraped (neither offers a permitted public feed API).
- **Latest in my field**: personalized with up to **two** locally derived
  two-word phrases from the user's **real** papers (demo records are excluded)
  or saved library sources. Window: 60 days personalized, 14 days broad.
  When there is no signal or no match, the feed falls back to a broad
  recent-articles feed and says so.
- **Following tab**: recent works (180 days) from researchers the user follows,
  queried by stable OpenAlex author IDs. Follows are **private and local** —
  no public profiles, follower counts, likes, comments or posting in the beta.
  Cap: **20** researchers per user.
- **Researcher suggestions**: authors of the works currently shown, with
  institution and ORCID (provider metadata), follow/unfollow actions, and an
  honest "no author ID" marker when OpenAlex has no stable author ID.
- **Feed guardrails**: date bounds, sane-year validation (1900 → today),
  `type:article|review`, `is_retracted:false`, title required, dedupe by DOI or
  normalized title. Future-dated/retracted/dataset/paratext records from the
  provider are dropped and counted, never displayed as "latest".
- **Caching and budgets**: 6-hour SQLite cache (`search_cache`, provider
  `openalex_feed`), manual refresh cooldown of **15 minutes**, and the shared
  **30/provider/user/day** OpenAlex quota. Broad feed ≈ $0.0001; personalized
  feed uses at most two calls (≈ $0.001 each); Following uses one call.
- **Save to library** from any feed card, preserving DOI, authors, venue,
  abstract, source and retrieval date.
- **API**: `GET /api/feed`, `POST /api/feed/refresh`,
  `GET /api/feed/following`, `POST /api/feed/following/refresh`,
  `GET|POST /api/feed/follows`, `DELETE /api/feed/follows/{id}`.
- **Database**: `followed_authors` (per-user, unique OpenAlex author index).
- **UI**: Latest/Following tabs, scholarly feed cards, author follow chips,
  compact workspace/deadline/suggestion rail, provider/caching disclaimer.
- **Top masthead navigation** replaces the left sidebar: brand, horizontal
  primary navigation, global scholarly search (runs a real Crossref + OpenAlex
  Discover query via a `sessionStorage` handoff), notification and mail buttons
  with honest invite-only-beta placeholders (no fake counts or messages), theme
  toggle, settings, profile dropdown and Add paper. Responsive menu at narrow
  widths; Settings is highlighted from the gear and profile menu.

### Changed
- The left sidebar is replaced by a sticky top masthead; Research Home
  (`#/home`) remains the landing/default route and `#/dashboard` an alias.
  Workspace stats and deadlines live in the Home rail instead of a separate
  landing page.
- `literature._consume_quota` is now the public `literature.consume_quota`,
  shared by Discover and the Home feed.

### Fixed
- Provider result sets are deduplicated **before** counting records dropped by
  validation, so `filtered_out` reflects invalid records rather than repeated
  hits across personalized queries.
- Stale-cache fallback now carries the live provider error
  (`errors.openalex`) instead of silently showing cached results with no reason.
- Authors without a stable OpenAlex ID show "no author ID" instead of a
  follow button that cannot work.

### Tests
- **82 passing** (74 → 82): impossible-date/type/retraction filtering, DOI and
  title dedupe, demo papers never personalizing, personalized vs broad
  fallback, cache hit + refresh cooldown + quota counting, honest provider
  failure with labelled stale fallback, follow CRUD/dedupe/cap/user scoping,
  following feed author-ID query, and feed endpoint authentication.
- Live browser smoke: real OpenAlex feed (20 items), follow → Following tab →
  save to library → refresh cooldown → unfollow → library delete, header search
  → real Discover results, notification/mail beta panels, Add paper, theme and
  settings, with zero console errors.

### Limitations
- The feed is **provider-indexed**, not exhaustive or real-time. OpenAlex
  coverage varies by field and publisher; "latest" never claims completeness.
- Feed source is OpenAlex only; Crossref remains the verification/Discover
  source because its recent-works data exposed implausible dates and lacks
  stable author IDs for follow queries.
- Author identity and ORCID are OpenAlex metadata, not independently verified.
- No public researcher profiles, follower counts, likes, comments or posting
  until Phase 7. ORCID profile import remains Phase 5.

## v0.8.0 — 2026-11-19 — Literature & Integrity (Phase 4b)

### Added
- **Local text extraction** (`research_hub/extract.py`): DOCX (stdlib
  `zipfile` + WordprocessingML), TXT/MD/TEX/CSV/BIB (stdlib, encoding
  detection), and PDF via **pypdf 7.1.1** (pure Python — verified installable
  on this machine). Paragraphs are stored with exact character offsets.
  Legacy `.doc`, `.rtf` and `.zip` return an explicit "not supported" message
  instead of a guess; scanned PDFs report that OCR is unavailable.
- **Extraction storage** (`research_hub/textstore.py`): extracted text is keyed
  to the document **version**, so a new upload never silently reuses stale
  text. The Originality tab shows extraction status per document.
- **Discover tab**: real search against **Crossref** and **OpenAlex**, merged
  and deduplicated by DOI or normalized title. Every result keeps its source
  badge and retrieval date; OpenAlex abstracts (CC0) are reconstructed from
  the inverted index. Crossref abstracts are deliberately not requested.
- **Local search cache + quotas**: identical searches are served from a
  24-hour SQLite cache; live calls are capped at **30 per provider per user
  per day**. The discover page shows today's usage.
- **Library tab**: save results or enter sources manually, dedupe by DOI
  (case-insensitive) or title + year, filter, link sources to a paper, add
  tags/notes, and export CSV. Saved metadata is never enriched with guesses.
- **Compare tab**: editable comparison matrices (default columns: Authors,
  Year, Venue, Method, Dataset, Key finding, Limitations, Relevance/gap).
  Rows can come from the saved library (only real stored fields are prefilled)
  or be manual; empty cells display as "Not available".
- **Originality tab**: deterministic **local** similarity — 5-word shingle
  Jaccard + token cosine, with paragraph-level matches located by token index
  and confirmed by shingle containment, reported with character offsets.
  Limits: 10 compared documents, first 100,000 words per document, 25 stored
  passages. Runs are stored with their payload and history.
- **Writing-quality report**: deterministic sentence length, estimated Flesch
  reading ease, heuristic passive-voice indicators, citation-marker counts,
  overused words and suggestions. It never rewrites text and is explicitly
  **not** an AI detector.
- **Authorship / AI-use declaration**: append-only, timestamped, signed by the
  authenticated user, with a generated journal-style disclosure. When AI use
  is declared, tools and purpose are required. Earlier declarations are
  preserved; a later one supersedes without erasing history.
- **API**: `POST /api/documents/{id}/extract`, `GET /api/documents/{id}/text`,
  `GET /api/lit/extraction-status`, `POST /api/writing/report`,
  `POST /api/lit/search`, `GET /api/lit/usage`, CRUD for
  `/api/lit/library`, CRUD for `/api/comparisons` (+ rows),
  `POST /api/similarity/run`, `GET /api/similarity/{id}`, and
  `GET|POST /api/papers/{id}/declaration`.
- **Database**: `document_texts`, `literature_items`, `search_cache`,
  `api_usage`, `comparison_matrices`, `comparison_rows`, `similarity_runs`,
  `authorship_declarations`.

### Fixed
- `values` is a reserved SQLite keyword — comparison cell payloads use the
  `cell_values` column (API still exposes `values`).
- Duplicate click handlers on re-rendered Discover/Library lists are guarded
  with a `dataset.bound` flag.

### Tests
- **74 passing** (60 → 74): DOCX/TXT extraction, honest extraction failures,
  version-stale detection, owner scoping, writing report determinism,
  mocked Crossref/OpenAlex merge + cache + quota, library dedupe, matrix
  prefill/edit/persistence, identical = 100% / disjoint = 0% similarity,
  stored runs, append-only declarations.
- Live browser smoke: all five tabs, real "protein structure prediction"
  search (20 results, 1/30 usage per provider), save → library → delete,
  matrix create → manual row → edit → reload → delete, zero console errors.

### Limitations
- **Drafts** is an honest "not in the beta" placeholder; no editor ships yet.
- Originality compares **only documents the user uploaded and extracted** — it
  is a similarity estimate, not a plagiarism determination, and makes no
  web-scale claim.
- PDF extraction is text-layer only (no OCR); `.doc`, `.rtf` and `.zip` are
  rejected with instructions.
- Declarations are author attestations, not automated verification. No AI
  humanizer or detector evasion exists by policy.
- ORCID profile import is still Phase 5.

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
