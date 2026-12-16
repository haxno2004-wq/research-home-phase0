# HAXNO AI Command Center

A lightweight, zero-cost Windows command centre for five independent project modules:
1. Income workflows
2. Quantitative paper trading (CSV-driven; no broker orders)
3. Faceless content production
4. Digital product production
5. Academic research SaaS

**Current architecture (v0.2):** Python stdlib-first. The dashboard is a standard-library
HTTP server (no Streamlit), the AI router uses `urllib` with a fixed provider chain —
**Ollama (local, optional) → Gemini → Groq → OpenRouter** — and there is no paid fallback.
Modules are discovered from `modules/*/manifest.json`, so new projects plug in without
touching the hub.

## Hardware profile

Designed for an 8 GB RAM Windows laptop. Run one job at a time. Heavy native-binary
packages (numpy/pandas) are **excluded on purpose**: Windows Application Control blocks
their DLLs on this machine, and the current feature set is pure Python anyway.

## 1. Install prerequisites

- Python 3.11 or 3.12 (64-bit) from https://www.python.org/downloads/windows/
  (tick **Add Python to PATH** during install)
- Git for Windows (recommended): https://git-scm.com/download/win

Restart PowerShell, then verify: `py --version`

## 2. Set up

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\install.ps1
```

This creates `.venv`, installs the small dependency set (apscheduler, fastapi,
uvicorn, pytest, pypdf), creates the SQLite database, and copies `.env.example` to `.env`.

Manual alternative:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m core.init_db
```

## 3. Configure AI (optional)

Open `.env` in Notepad:

- **Local (recommended, ₹0, no key):** install Ollama (`winget install Ollama.Ollama`),
  pull a small model (`ollama pull qwen3:4b`), then set `ENABLE_LOCAL_LLM=true`
  and `OLLAMA_MODEL=qwen3:4b`.
- **Cloud free tiers:** Gemini (https://aistudio.google.com/app/apikey),
  Groq (https://console.groq.com/keys), OpenRouter (https://openrouter.ai/settings/keys).
  Set both the key AND a valid model ID; check each provider's current free-tier terms.

Leave unused entries blank. Router order: **Ollama (if enabled) → Gemini → Groq → OpenRouter**.
A provider failing does not silently fall through to a paid option; with no providers
configured, AI calls return a clean 503.

## 4. Run

| What | Command | Where |
|---|---|---|
| Dashboard | `.\scripts\start_dashboard.ps1` | http://127.0.0.1:8501 |
| Research Hub (flagship) | `.\scripts\start_research_hub.ps1` | http://127.0.0.1:8001 |
| REST API (optional) | `.\scripts\start_api.ps1` | http://127.0.0.1:8000/docs |
| Scheduler (manifest crons) | `.\.venv\Scripts\python.exe -m core.scheduler` | runs in foreground |
| Tests | `.\scripts\run_tests.ps1` | 299 tests |
| Sentinel (one check) | `.\.venv\Scripts\python.exe -m research_hub.sentinel check` | see `SENTINEL.md` |
| Ops Desk (one check) | `.\.venv\Scripts\python.exe -m ops check` | see `OPS_DESK.md` |
| Ops Desk (scheduler) | `.\.venv\Scripts\python.exe -m ops loop` | runs in foreground |

**First run (Research Hub):** open the app and create the administrator
account, then use **Administration → Invite a researcher**. Invite codes are
one-time and shown once; they are not emailed. There is no public signup.

Dashboard shows: module cards with run buttons, task history (with task names and
success/error status), module events, and 7-day metric rollups.

## 5. Add a new project (the plugin system)

```powershell
.\scripts\new_project.ps1 -Id m6_newsletter
```

Then edit `modules\m6_newsletter\manifest.json` (name, cron schedule) and implement
`run(payload)` in `agent.py`. Restart the dashboard — the module appears automatically.
Use `core.hub.Hub("m6_newsletter")` to emit `.event(...)` and `.metric(...)`.

## 6. What works in this build (v0.10.0)

- **Research Home (Phase 4c)**: the landing page is a scholarly latest-papers
  feed from **OpenAlex open metadata (CC0)** — no Google Scholar or
  ResearchGate scraping. **Latest in my field** is personalized from the user's
  real papers (demo records excluded) or saved sources, with a labelled broad
  fallback; **Following** shows recent work from researchers the user follows.
  Follows are **private and local** (max 20) — no public profiles, follower
  counts, likes or comments in beta. Guardrails drop future-dated, retracted,
  dataset/paratext and non-article records; results are cached 6 hours with a
  15-minute refresh cooldown and the shared 30/provider/user/day quota.
  Save-to-library keeps source + DOI + retrieval date. Workspace stats,
  deadlines and researcher suggestions sit in a compact rail.
- **Masthead + workspace rail (v0.9.0; Evidence Desk v0.9.6)**: a sticky top
  header carries **global scholarly search** (real Discover query), Add paper,
  theme toggle, settings and profile menu; primary sections live in a deep tide
  rail on desktop and a full-width drawer at narrow widths. Notifications and
  mail remain honest beta placeholders (no invented counts).
- **UI/UX audit (v0.9.1)**: every route checked at 360/768/1024/1440 px with no
  page-level overflow; compact 109 px tablet header with search overlay; rail
  above the feed on narrow screens; accessible dialogs (focus trap, scroll lock,
  focus return), keyboard table rows, skip link, `aria-current`/`aria-busy`,
  labelled searches, wrapping metadata and honest data-egress wording in
  Settings. Lighthouse 1.00 accessibility, best practices and SEO.
- **Sentinel watchdog (v0.9.2)**: a free, stdlib-only local watchdog outside the
  web process. `GET /healthz` checks service + SQLite + disk; stale/missing
  backups are created and verified; only **expired** sessions and cache rows are
  purged; logs rotate past a size cap. Restart is optional, operator-supplied,
  shell-free, and capped at 3 failures / 30-minute cooldown / 2 per day.
  Settings → **System health** is read-only (last run, disk, backup age,
  incidents). No AI calls, no manuscript or user-data transmission. See
  `SENTINEL.md`.
- **Ops Desk (v0.10.0, Ops Desk 0.1.0)**: a free, stdlib-only multi-agent layer
  beside Sentinel. A deterministic master plus `sentinel`, `flow`, `security`
  and `data_guard` sub-agents run on fixed cadences, deduplicate findings into
  `data/ops.db`, auto-resolve after healthy checks, and notify through a local
  JSONL log by default (ntfy/Telegram/webhook opt-in). Security checks are
  defensive and origin-locked; the flow agent exercises the real login, summary,
  paper-list and CSRF logout journey; data guard is read-only. Only Sentinel may
  self-heal. AI triage is off by default, capped and advisory only. See
  `OPS_DESK.md`.
- **ORCID public-record import (v0.9.3)**: enter a public ORCID iD (checksum
  validated) and, after explicit consent, import the works listed on that
  public record through the read-only ORCID API v3.0. Only the iD is sent; no
  OAuth token or password is stored. Each work keeps title, year, venue and DOI
  with source + retrieval time; authors omitted by ORCID stay blank and are
  never inferred. Re-imports link by stable work key, DOI or exact title+year;
  ambiguous matches and duplicates are skipped, demo papers are never matched,
  and ORCID rows never count as Crossref/OpenAlex verification. ORCID's public
  API licence is **non-commercial** and prohibits continuous polling, so this
  is a beta-only integration to review, license or remove before any
  revenue-generating launch. ORCID **login** remains post-beta.
- **Atlas design + citation network (v0.9.4)**: the chosen Atlas direction is
  live — warm-paper light theme (default) and deep-navy dark, serif Reading
  Room titles, Lumen spacing/motion. Literature → **Network** draws a one-hop
  citation graph from stored OpenAlex references plus OpenAlex citing works
  (`cites:`), cached 24 hours under the shared quota. Edges are typed
  (connected work cites seed / seed cites connected work); shared keywords are
  never drawn as citations. Selection is synchronized across graph, list and a
  detail panel with source + retrieval date; partial, empty and unavailable
  states are labelled, and node size is degree in this view, not a citation
  count. Verified at 360/768/1024/1440 px and in dark mode with zero overflow
  and zero console errors; Lighthouse 1.0 accessibility/best-practices/SEO.
- **Submission workspace (v0.9.5)**: every paper has a per-journal submission
  pack built from stored DOAJ/OpenAlex facts plus four explicit author tasks.
  Unknown facts stay "unknown" and never block approval; known negatives (APC
  applies, not in DOAJ) are done with a caution detail. The cover letter uses
  only stored title/authors/journal/profile fields and an optional verbatim
  authorship/AI-use declaration — no novelty, fit or acceptance claims.
  Draft → approved → submitted records the signed-in actor and timestamp;
  approval only blocks on required to-do items, and new attempts keep prior
  packs in history. Export as text or use **Print / PDF**, which isolates the
  pack for a clean browser print. HAXNO never submits to journals; journal
  options exclude OpenAlex conferences/workshops/repositories when their type
  is known.
- **Multi-user security (Phase 7, v0.9.6)**: first-run setup creates the
  administrator; afterwards registration is **invite-only** via one-time,
  hashed, 7-day codes (revocable; no email is sent). Admin/researcher roles,
  an admin console for invites, roles, password resets and the audit log, and
  last-admin protection. Every paper, document, library item, comparison,
  similarity run, declaration, submission pack, follow, ORCID import and usage
  row is scoped server-side by user. State-changing API calls require a
  double-submit CSRF token; login is throttled at 5 failures/15 minutes and
  registration at 10/IP/hour; CSP/XFO/nosniff/no-referrer/permissions headers
  ship, with HSTS + Secure cookies on HTTPS. Signed-in users can download a
  local ZIP (`data.json` + every stored document version) or delete their
  account after confirming their password. Sixteen new tests; **141 passing**.
- **Evidence Desk UI (v0.9.6)**: the Codex redesign is the active theme —
  mineral/tide/coral palette (teal `#0F626B`, coral `#C76B4D`, tide rail
  `#15313A`), split auth page, workspace home, icon navigation, system-UI
  controls with Cambria reading titles, sentence-case labels, wrapping tabs and
  a stretched mobile home rail. The mobile drawer has 46 px targets, open/close
  labels and Escape-to-close with focus return. In-app route changes use View
  Transitions when supported and motion is allowed; the initial sign-in render
  does not. Earlier Atlas layers remain in the stylesheet for shared network,
  pack and print styles.
- **Research Hub (flagship)**: first-run administrator setup then invite-only
  accounts (scrypt password hashing, hashed session tokens), document library
  with validated uploads (magic-byte sniffing, 25 MB cap, duplicate rejection),
  folders/tags/search, version tracking with per-version downloads, researcher
  profile; paper lifecycle tracking across 16 stages, submission kanban board,
  Research Home with deadlines + suggestions, paper status history with
  timestamps, demo-data system (`DEMO DATA — NOT REAL`), professional UI with
  light/dark themes.
- **Literature & Integrity (Phase 4b)**: real **Discover** (Crossref +
  OpenAlex, merged/deduped, source badges + retrieval dates, 24-hour local
  cache, 30/provider/user/day cap), **Library** (save/dedupe/filter/tags/notes/
  paper link/CSV), **Compare** (editable matrices prefilled only with real
  stored fields), and **Originality** (local-only 5-word shingle Jaccard +
  token cosine + paragraph matches with offsets, deterministic writing-quality
  report, append-only authorship/AI-use declaration). Local DOCX/TXT/PDF text
  extraction (`pypdf`, pure Python) is version-keyed and never transmitted.
  **Drafts** is an honest post-beta placeholder. Similarity is an estimate,
  not a plagiarism verdict.
- **Scholarly UI + merged workspaces (Phase 4a)**: warm-paper/serif design,
  split sign-in page (username or email), **Papers & Submissions** in one
  workspace (manuscripts + submission board), and **Literature & Integrity**
  as one section. ORCID identity badge on the portfolio.
- **Verified sources (Phase 3)**: one-click paper verification against Crossref +
  OpenAlex (+ DOAJ journal check) — stores the official record and indexed
  reference list with source + retrieval date; failures are reported honestly,
  never fabricated; only the DOI/ISSN is transmitted, documents never leave the
  machine.
- **Researcher Portfolio**: presentation-ready page (identity, ORCID, stat tiles,
  publications with DOI links, honest "Data unavailable" citations until
  verified, print/PDF export).
- **Journal Finder (Phase 3)**: pick a paper (title/abstract/keywords + optional
  pasted text) and get candidate journals from DOAJ + OpenAlex — real
  publisher/license/APC/review facts and OpenAlex works/citations/h-index with
  source + retrieval date, filters for license/APC-free/DOAJ-listed, and an
  explicitly honest keyword-overlap score (an estimate, **not** an acceptance
  prediction). Local stdlib phrase analysis; only the two derived search
  phrases leave the machine. One stored run per paper (~$0.002 OpenAlex/run).
  See `PROJECT_STATUS.md` for the phase tracker.
- Stdlib dashboard: runs, events, metrics, module registry (with "Open" links).
- SQLite persistence: `projects`, `task_runs` (with task names), `events`, `metrics_daily`.
- Manifest-driven plugin registry + `new_project.ps1` scaffolder (BOM-safe).
- AI gateway: fixed provider chain, local-Ollama option, structured result dict,
  `provider_status()` diagnostics, clean 503 when nothing is configured.
- FastAPI service (`/health`, `/providers`, `/projects`, `/runs`,
  `/projects/{id}/run`, `/ai/generate`).
- APScheduler entry point reading cron schedules from module manifests.
- Paper-trading signal calculation from a local CSV (SMA-20 + 20-day breakout +
  volume filter, stdlib only). Educational signals only.
- 299 passing tests (1 skipped) with per-test temp databases (no live-DB pollution).

## 7. What is intentionally not automated yet

This is a runnable foundation, not a finished production system. You must still connect
lawful data sources, review outputs, and build each business workflow. No automatic
publishing, payments, live trades, financial advice, journal submission, or web
scraping is enabled. Full build plan: `docs/04_roadmap_8weeks.md`.

### Paper trading CSV

Columns: `date,open,high,low,close,volume` (see `data/sample_ohlcv.csv`).
Pass the path via the API payload (`{"csv_path": "..."}`) — a dashboard upload
widget is on the roadmap. Signals are illustrative research only: they exclude fees,
slippage, corporate actions, survivorship bias, and execution. Not live-trading advice.

## 8. Resource guidance for 8 GB RAM

- Keep one dashboard and (optionally) one API process open.
- Schedule one job at a time; avoid large local models (Tier-A models ≤4B only via Ollama).
- Keep ≥15 GB free disk; back up `data/` and `outputs/` regularly; stop the app before
  copying the SQLite file.

## 9. Folder map

```text
HAXNO_AI_Command_Center/
  core/        database, ai_router, registry (+manifest discovery), hub SDK,
               task_runner, scheduler, config, init_db
  modules/     five built-in projects + _template/ (copy for future projects)
  dashboard/   stdlib HTTP dashboard (:8501)
  api/         FastAPI service (:8000)
  research_hub/ flagship Research Hub (FastAPI + vanilla JS SPA, :8001)
  ops/         Ops Desk: master + sentinel/flow/security/data_guard agents
  deploy/      host-agnostic Caddy/systemd/env/backup templates + runbook
               (templates only; no host or credentials assumed)
  branding/    parent-name audit + on-hold Veriloquy assets (see NAMING_AUDIT.md)
  tests/       pytest suite (temp-DB isolated)
  scripts/     install, launchers, new_project.ps1, clean_test_rows.py,
               handoff.py (the Freebuff <-> opencode board CLI),
               relay.py + relay_task.ps1 (automatic failover on a timer)
  data/        SQLite DB + sample CSV          (git-ignored)
  outputs/     generated drafts and reports    (git-ignored)
  logs/        application logs                (git-ignored)
  docs/        master blueprint, machine-reality notes, design lab
  SENTINEL.md  watchdog safety contract, commands, scheduling
  OPS_DESK.md  multi-agent monitoring, safety contract, notifications
  COMPANY_SITE_PLAN.md  static showcase site plan (not built)
```

## 10. Next milestones

1. Branding: **Veriloquy was rejected** on 2026-12-04; **Evidencefold** is the
   working parent/studio name, but execution is **deferred until project
   revenue** — no search, domain, logo or registrar spend yet. See
   `docs/07_zero_spend_finalization.md` and `branding/NAMING_DECISION_MEMO.md`.
   Verify the entity, trademark and domain only when the revenue gate is met,
   then build the static showcase site (see `branding/README.md` and
   `COMPANY_SITE_PLAN.md`).
2. Research Hub + Ops Desk deployment: the host-agnostic templates and runbook
   are ready in `deploy/`, but a real host, domain, SSH key and TLS certificate
   are still outstanding. No restore drill has run and Phase 9a is not complete.
3. Trading: real market-data adapter + cost model + equity curve + gatekeeper
   (see `docs/03_module_blueprints.md` Module 2).
4. Content: script → TTS → render pipeline (one short video end-to-end).
5. Income: pick one niche, seed the programmatic data site.
6. Products: daily trend collector + idea scorer.
7. Research SaaS: OpenAlex literature-survey prototype.
8. Only after local validation: hosted deployment + payments (still ₹0 tiers first).

Do not add paid hosting or paid APIs unless you explicitly decide to change the
zero-cost constraint.
