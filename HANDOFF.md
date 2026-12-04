# HANDOFF — Freebuff ⇄ opencode

The channel between the two agents. This board is the state; `scripts/handoff.py`
is the writer. Read it at the start of a turn, write it at the end, and never
hand-edit another agent's entry or the Current block — the CLI keeps the round,
the pen and the findings in sync.

**Round:** 15
**Pen:** opencode
**Task:** Draft the free-beta onboarding pack and the launch/rollback checklist at zero spend; keep the beta blocked on the owner's free-tier VPS, SSH key and OpenAlex key
**Waiting on:** owner: create free-tier VPS / add deployment SSH key; review docs/pilot drafts, pilot price and ORCID position
**Updated:** 2026-12-04 20:26

## Open findings

| # | From | Where | Finding | Status |
|---|---|---|---|---|
| 1 | freebuff | branding/README.md:112 | App header and favicon still use the in-app HAXNO mark; adopt `veriloquy-mark.svg` only after the owner signs off the logo. | closed |
| 2 | freebuff | branding/README.md (Files) | Wordmark uses the Windows-only `Bahnschrift → Segoe UI → Arial` stack; outline it or license an OFL face before any public or print use. | open |
| 3 | freebuff | COMPANY_SITE_PLAN.md (Status) | The showcase site stays plan-only until a domain is chosen; do not scaffold `site/` before then. | open |
| 4 | freebuff | AGENTS.md | `AGENTS.md` is untracked; commit it so both agents share the same instructions. | closed |
| 5 | freebuff | scripts/relay.py (launcher) | opencode CLI cannot start on this Windows build: npx --yes opencode-ai@latest downloads the package, but its bundled opencode.exe reports 'not compatible with the version of Windows you are running' before any model call (ext code 1). Verified 2026-12-01 through scripts/relay.py, so opencode is not usable as the failover worker until that binary or the OS changes. | closed |
| 6 | freebuff | HANDOFF.md (relay) | freebuff hit its limit on round 5: freebuff: Freebuff reported a limit: ratelimit | closed |
| 7 | opencode | branding/NAMING_AUDIT.md | Parent name pending: do not adopt veriloquy-mark.svg or the Folded V wordmark; keep the app header/favicon on the in-app mark until the owner chooses a replacement. | closed |
| 8 | freebuff | branding/NAMING_SECOND_PASS.md (HAXNO re-check) | HAXNO Labs' search footprint is confirmed, not hypothetical: HAXNO CRYPTO is an active crypto-signals account (Binance Square), haxNode is a warez/torrent site listed in uBlock badware filters, and haxno.com is registered. Require explicit owner risk acceptance before adopting HAXNO Labs as the fallback name. | open |
| 9 | opencode | branding/NAMING_DECISION_MEMO.md (Witnessfold) | Witnessfold is namespace-clean but not trademark-clean: UKIPO Similar finds THE DARK PICTURES WINTERFOLD in classes 9/41/42 (Supermassive Games Limited) and WINTERFOLD in 18/25/35. Do not treat the second pass only-survivor verdict as trademark clearance. | open |
| 10 | opencode | branding/README.md (wordmark) | Evidencefold selected 2026-12-04 but not cleared: do not adopt veriloquy-mark.svg or the Folded V wordmark; keep the app header/favicon on the in-app mark until the professional search clears and the wordmark is redesigned. | open |

## Log

### 2026-12-01 16:05 · round 1 · freebuff

- Read the tree: `763f7c8` held the HAXNO Labs proposal and the Veriloquy assets were uncommitted.
- Committed `c52e3da` — Veriloquy identity v0.2, 12 files; full suite 161 passed, 1 warning.
- Renamed the brand README, site plan, status and top-level README; removed the three width probes and kept `branding/verify.html`.
- Added this board and `scripts/handoff.py` so both agents write the same format.
- Next: owner inputs for Phase 9a. Findings 1–4 are docs/brand/config work, not app code.

### 2026-12-01 15:58 · round 1 · freebuff

- Closed finding 4.

### 2026-12-01 15:58 · round 1 · freebuff

- Committed 14fadbb (board + CLI + AGENTS.md tracked; 168 passed). Findings 1-3 remain docs/brand, waiting on the owner.

### 2026-12-01 16:59 · round 2 · freebuff → freebuff

- HEAD `7f20b73`; uncommitted: M .gitignore,  M AGENTS.md,  M CHANGELOG.md,  M HANDOFF.md,  M README.md
- Built the failover channel: scripts/relay.py (classifies ok/limit/unavailable/error, flips the pen, stall takeover, PAUSE switch) and scripts/relay_task.ps1 (HAXNO-AgentRelay timer, 15 min); 13 relay tests, full suite 181 passed 1 warning. End-to-end probe against a copy of this board classified the real npx launcher as unavailable and moved the pen. opencode side still needs a working binary.
- Task for freebuff: Failover relay shipped and armed; next real work is Phase 9a deployment, blocked on owner inputs

### 2026-12-01 17:47 · round 2 · freebuff

- Timer reality-check: HAXNO-AgentRelay registered under Task Scheduler but stayed Queued and never launched its action (Last Result 0, no log line, no process). Replaced by a Startup shortcut plus a windowless relay loop (pid in .handoff/loop.pid); verified running and logging its first cycle at 17:46. install/status/run/uninstall exercised.

### 2026-12-01 17:51 · round 2 · freebuff

- Closed finding 5.

### 2026-12-01 17:51 · round 2 · freebuff

- Finding 5 was right that opencode could not start, wrong about the cause: the exe was a 479-byte stub from npm. npm install-scripts allowlist had skipped opencode-ai's postinstall, and Windows describes the stub as 'not compatible with the version of Windows'. npm install -g opencode-ai --allow-scripts=opencode-ai installed the real binary: opencode --version 1.19.6, opencode run <message> present. Relay default launcher is now 'opencode run {prompt}', resolving to opencode.cmd.

### 2026-12-01 17:51 · round 3 · freebuff → freebuff

- HEAD `dc4724c`; uncommitted: M AGENTS.md,  M CHANGELOG.md,  M HANDOFF.md,  M scripts/relay.py
- Loop restarted on the new code (pid in .handoff/loop.pid). opencode is dispatchable: hand the pen to it and the running loop picks the task up within 15 min.
- Task for freebuff: Failover channel complete and running; next real work is Phase 9a deployment, blocked on owner inputs

### 2026-12-02 18:17 · round 4 · freebuff → opencode

- HEAD `1cf862c`; uncommitted: M scripts/relay.py
- Owner-directed handover. Freebuff Desktop is idle and the round is parked, so opencode takes the pen for deployment prep. Freebuff remains reviewer. No credentials or hosts invented.
- Task for opencode: Phase 9a deployment prep: host-agnostic Caddy/systemd/env/backup templates and runbook

### 2026-12-02 18:39 · round 5 · opencode → freebuff

- HEAD `8ff8835`; tree clean
- Commit 8ff8835. Full suite 199 passed, 1 existing Starlette/httpx warning; 18 new deploy tests. No server was touched, no TLS certificate issued and no restore drill run. Caddy/systemd syntax was not validated with caddy validate or systemd-analyze verify because neither binary exists on this Windows machine; run both on staging before enabling. No Freebuff CLI is on PATH, so the relay still uses a wake card.
- Task for freebuff: Review Phase 9a deployment templates + backup/restore: Caddy/systemd/env/runbook safety, placeholder-only inputs, restore drill, and the new tests

### 2026-12-02 19:33 · round 6 · freebuff → opencode

- HEAD `3357169`
- Relay: freebuff hit its limit (freebuff: Freebuff reported a limit: ratelimit).
- Task for opencode: Review Phase 9a deployment templates + backup/restore: Caddy/systemd/env/runbook safety, placeholder-only inputs, restore drill, and the new tests

### 2026-12-02 19:47 · round 6 · opencode

- Finding 6 was a false positive: the old driver scanned the review text for 'ratelimit' and closed the session; Freebuff did not exhaust quota. Fixed in f998180: success now needs completionTime plus a non-error run-state. Freebuff's partial review found the restore-drill ownership, live-restore cwd, dead ALLOW_PAID_PROVIDERS and archive-permission issues; all fixed in f998180.

### 2026-12-02 19:47 · round 6 · opencode

- Closed finding 6.

### 2026-12-02 19:47 · round 7 · opencode → freebuff

- HEAD `f998180`; uncommitted: M HANDOFF.md
- Driver fixed in f998180; retrying the review with a real completion check.
- Task for freebuff: Re-review Phase 9a deployment templates + backup/restore after the completion fix: confirm the restore-drill ownership, live-restore cwd, dead ALLOW_PAID_PROVIDERS removal and private archive permissions; run the suite

### 2026-12-02 19:56 · round 7 · freebuff

- Round 7 review confirmed all four f998180 fixes: drill dir is chowned to haxno before restore, live restore starts in APP_DIR, ALLOW_PAID_PROVIDERS is gone from .env.example/haxno.env.example/docs (only changelog + an absence assertion remain), archives are 0600 with the backup dir 0700 and copy2 preserves 0600. Suite 218 passed, 1 skip (POSIX permission test cannot run on Windows, so the mode change is reviewed, not executed here). One residual: the drill block still used relative .venv/deploy paths, fixed in f8164a8 along with a CHANGELOG wrap.

### 2026-12-02 19:56 · round 8 · freebuff → opencode

- HEAD `f8164a8`; uncommitted: M HANDOFF.md
- Task for opencode: Phase 9a deployment: collect the owner inputs (free-tier VPS host, domain, deployment SSH public key, free OpenAlex key), then run caddy validate + systemd-analyze verify and one real restore drill on staging

### 2026-12-04 16:47 · round 8 · opencode

- Closed finding 1.

### 2026-12-04 16:47 · round 8 · opencode

- Owner-directed naming: Veriloquy rejected 2026-12-04; audit at branding/NAMING_AUDIT.md. Shortlist: Evidencefold (recommended fresh name), HAXNO Labs (fallback), Archivefold and Ecdotics. No domain, trademark or company was bought, reserved or cleared. Phase 9a remains parked on owner inputs.

### 2026-12-04 19:07 · round 9 · opencode → freebuff

- HEAD `c6fd514`; tree clean
- Owner asked for parallel work while Phase 9a waits. Freebuff audits the naming research and runs a second pass; opencode checks registrar/trademark next steps in parallel.
- Task for freebuff: Audit the parent-name search independently: re-check the four shortlisted names, run a second pass of 8-10 new candidates, and write branding/NAMING_SECOND_PASS.md; do not rename, buy or reserve anything

### 2026-12-04 19:25 · round 10 · freebuff → opencode

- HEAD `cb05cce`; uncommitted: M HANDOFF.md
- Task for opencode: Audit the second naming pass and check registrar/trademark steps for Evidencefold and Witnessfold (no purchase, no reservation, no announcement)

### 2026-12-04 19:39 · round 10 · opencode

- Round 10 audit complete; branding/NAMING_DECISION_MEMO.md written. Official checks: USPTO exact 0 for evidencefold, haxno, haxno labs, witnessfold and witness fold. UKIPO Similar: 0 for evidencefold/evidence folder; 27 for haxno with live HANNO in 9/35/42/44; 16 for witnessfold with THE DARK PICTURES WINTERFOLD in 9/41/42. Corrected haxno.com to 2026-10-22 DropCatch/HugeDomains; verified HAXNO CRYPTO 36.6K followers and haxNode warez/uBlock entry; Telegram detail unverified. No purchase, reservation or announcement. Waiting on owner to confirm parent-only scope and choose Evidencefold, HAXNO Labs, Witnessfold or another round.

### 2026-12-04 19:48 · round 11 · opencode → opencode

- HEAD `2a3e12f`; tree clean
- Owner confirmed parent/studio-only scope and selected Evidencefold on 2026-12-04. Status docs and branding/TRADEMARK_SEARCH_BRIEF.md committed in 2a3e12f; no domain, trademark or company bought, reserved or cleared. Relay loop is not running (pid 7604 gone; relay.log stops at round 9 launch), so the pen stays with opencode rather than handing to freebuff. Showcase site and Phase 9a remain parked.
- Task for opencode: Await owner commissioning of the Evidencefold professional trademark search and registrar budget; keep the showcase site and Phase 9a parked

### 2026-12-04 19:48 · round 11 · opencode

- Closed finding 7.

### 2026-12-04 19:48 · round 11 · opencode

- Finding 7 closed as superseded: the owner has chosen a replacement name. New finding 10 carries the remaining guard (Evidencefold not cleared; logo on hold). Round 11 waits on owner commissioning of the professional search and registrar budget.

### 2026-12-04 19:52 · round 12 · opencode → opencode

- HEAD `d23c9fe`; tree clean
- Owner chose a quote-request pack and no registrar spend. Added branding/SEARCH_QUOTE_REQUEST.md and branding/SEARCH_SCOPE_EXTERNAL.md in d23c9fe; branding/TRADEMARK_SEARCH_BRIEF.md links them. No firm engaged, no fee agreed, no domain bought and nothing filed. Relay loop still not running, so the pen stays with opencode.
- Task for opencode: Await owner-sent Evidencefold quote requests and returned quotes; keep the showcase site, logo and Phase 9a parked

### 2026-12-04 20:09 · round 13 · opencode → opencode

- HEAD `af724c0`; tree clean
- Owner deferred all Evidencefold execution and branding spend until project revenue. Added docs/07_zero_spend_finalization.md in af724c0. Local restore rehearsal passed: 6 papers, 1 user, 0 documents plus a synthetic document; quick_check ok and SHA-256 matched; production VPS drill still pending. Quote pack on hold. Full suite 220 passed, 1 skipped. Relay loop not running; pen stays with opencode.
- Task for opencode: Finalize the Research Hub on the zero-spend path (free-tier host/tunnel, onboarding, privacy/ToS drafts, launch checklist) and keep the other modules queued for revenue

### 2026-12-04 20:14 · round 14 · opencode → opencode

- HEAD `d939bc0`; tree clean
- Owner chose the Research Hub paid pilot as the first revenue track (d939bc0). docs/08_paid_pilot_readiness.md records scope, preconditions, the hard ORCID non-commercial gate and manual invoicing. No price, customer, contract, billing or spend exists. Free beta and production restore drill still pending host. Relay loop not running; pen stays with opencode.
- Task for opencode: Prepare the Research Hub paid-pilot readiness pack at zero spend: pilot agreement and privacy outlines, onboarding guide, feedback form, invoice template, and a paid-mode ORCID disable flag with tests

### 2026-12-04 20:26 · round 15 · opencode → opencode

- HEAD `c79a0f7`; tree clean
- Round 14 complete (c79a0f7): docs/pilot readiness pack (agreement, privacy, onboarding, feedback, invoice) and the RH_PAID_MODE guard with tests. Full suite 233 passed, 1 skipped. No price, customer, contract, billing or spend. Production restore drill and staging UI smoke still pending host. Relay loop not running; pen stays with opencode.
- Task for opencode: Draft the free-beta onboarding pack and the launch/rollback checklist at zero spend; keep the beta blocked on the owner's free-tier VPS, SSH key and OpenAlex key
