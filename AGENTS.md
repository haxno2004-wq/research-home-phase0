# AGENTS.md

Instructions for any AI coding agent working in this repo (opencode, Freebuff, aider, qodo).
Read this file before your first edit. It describes the project, the hard constraints, the
commands, and how two agents share the work without overwriting each other.

## What this project is

**HAXNO AI Command Center** — a zero-cost, Windows-local Python command centre.
The flagship product is **HAXNO Research Hub** (`research_hub/`, FastAPI + vanilla-JS SPA,
port 8001); the rest is a plugin hub (`core/`), a stdlib dashboard (`dashboard/`, 8501),
an optional FastAPI service (`api/`, 8000), five modules (`modules/`), and two
stdlib-only operations layers (`ops/` Ops Desk, `research_hub/sentinel.py`).

Current version: **v0.10.0**. Authoritative state: `PROJECT_STATUS.md`.
Architecture and data model: `ARCHITECTURE.md`. Safety contracts: `SENTINEL.md`, `OPS_DESK.md`.

## Hard constraints (do not break these)

1. **Zero cost.** No paid hosting, paid API, or paid dependency. Free tiers only.
2. **Stdlib-first Python.** `requirements.txt` is deliberately tiny (apscheduler, fastapi,
   uvicorn, pytest, pypdf, httpx). **Never add numpy/pandas or any native-binary package** —
   Windows Application Control blocks their DLLs on the target machine.
3. **8 GB RAM laptop.** One job at a time; small local models (≤4B) only.
4. **Honesty over completeness.** Unknown data is shown as "unknown"/"unavailable", never
   invented, never estimated silently. Demo rows stay flagged `DEMO DATA — NOT REAL`.
   Scores are labelled estimates, not verdicts or predictions.
5. **Privacy.** Documents, manuscripts and extracted text never leave the machine. Only
   DOIs/ISSNs/public identifiers go to Crossref, OpenAlex, DOAJ, ORCID.
6. **No automation of legal risk:** no journal submission, no live trades, no payments,
   no scraping of Google Scholar/ResearchGate.
7. **Loopback only** until deployment. Never bind 0.0.0.0 in local development.

## Commands (Git Bash on Windows)

```bash
./.venv/Scripts/python.exe -m pytest -q                  # full suite (161 tests, ~66 s)
./.venv/Scripts/python.exe -m pytest tests/test_x.py -q   # one file
./.venv/Scripts/python.exe -m core.scheduler              # module crons (foreground)
./.venv/Scripts/python.exe -m ops check                   # one Ops Desk pass
./.venv/Scripts/python.exe -m research_hub.sentinel check # one Sentinel pass
./scripts/start_research_hub.ps1                          # 127.0.0.1:8001
./scripts/start_dashboard.ps1                             # 127.0.0.1:8501
```

Use the `.venv` interpreter explicitly; do not install into system Python.
There is no Node build step — `research_hub/static/` is served as-is (check JS with
`node --check research_hub/static/app.js` after edits).

## Conventions

- **Tests are temp-DB isolated** (`conftest.py` fixtures). Never point a test at
  `data/*.db`. A change to a domain layer needs a test in the same commit.
- **Per-user scoping is server-side.** Any new research table or endpoint must filter by the
  authenticated `user_id`; state-changing API calls need the double-submit CSRF token.
- **Schema changes** go through `research_hub/db.py` migrations and are additive; the live DB
  in `data/` must not be hand-edited.
- **New modules** are discovered from `modules/*/manifest.json`; scaffold with
  `./scripts/new_project.ps1 -Id <id>` and implement `run(payload)` in `agent.py`.
- **Docs move with code:** a shipped phase updates `CHANGELOG.md` + `PROJECT_STATUS.md`
  (version, test count, verified viewports). Keep the honest-limitations list current.
- Commit messages follow the existing style: `Phase N: <scope> (vX.Y.Z)`.

## Working with two agents

- **Freebuff (review/plan)** reads the repo, reviews diffs, writes docs/config/`AGENTS.md`
  and flags bugs. **opencode (implement)** writes feature code. Keep to this split unless the
  owner says otherwise.
- Before editing, run `git status`. If the tree is dirty with someone else's work, do not
  overwrite it — finish, commit, or ask.
- Never run two agents on the same files simultaneously. Commit small and often so the
  other agent can review a real diff instead of half-finished edits.
- After a change: run the affected tests, then the full suite before committing.
  Report failures as failures; never weaken an assertion or skip a test to get green.

## The handoff loop (how the two agents actually talk)

There is no socket between agents. The repo *is* the channel, and the channel now has a
board: **`HANDOFF.md`** holds the state, and **`scripts/handoff.py`** (stdlib only, no
dependencies) is the only writer, so the format cannot drift between agents.

**At the start of every turn** (both agents):

```bash
./.venv/Scripts/python.exe scripts/handoff.py status --as freebuff   # or --as opencode
```

It prints the round, who holds the pen, the task, waiting-on, HEAD with uncommitted
files, and every open finding. It exits 1 when the other agent holds the pen — stop,
do not start a second edit on the same files.

**At the end of every turn**, hand the pen over or record what happened:

```bash
# move the pen and set the next task (bumps the round)
./.venv/Scripts/python.exe scripts/handoff.py handover \
  --from opencode --to freebuff --task "review Phase 7 auth" --waiting "owner: VPS host"

# keep the pen, just log the result
./.venv/Scripts/python.exe scripts/handoff.py note --from freebuff --text "Suite green at c52e3da."
```

Review findings are rows, not prose — `finding --from freebuff --where "file.py:12"
--text "what is wrong + suggested fix"` — and the implementing agent closes each one
with `resolve --id N --from opencode` after it lands.

The loop itself is unchanged:

1. **Owner** states one task in plain language to opencode (or to Freebuff).
2. **opencode implements** it, runs the affected tests, and commits (`Phase N: …`).
   Uncommitted work is invisible to the other agent — commit before handing over.
3. **Freebuff reviews** the commit: `git show HEAD`, `git diff HEAD~1`, run the suite,
   check constraints (stdlib-only, per-user scoping, honesty rules, docs updated).
4. **Freebuff writes findings** as rows on the board (bug, file:line, why, suggested fix)
   and fixes only docs/config/`AGENTS.md` itself.
5. **opencode applies the fixes**; repeat from step 2. Never both edit the same file in
   the same round.

Rules that keep it from breaking: `git status` before every edit; never `git checkout --`
or `git stash` over someone else's work; `HANDOFF.md` is append-only through the CLI, so
never hand-edit another agent's entry or the header block; one running pytest at a time
is fine (temp DBs), but do not start/stop the live app on 8001 while the other agent is
smoke-testing it.

## Current focus

Live state and the current pen are always in **`HANDOFF.md`**; `PROJECT_STATUS.md` is the
longer record. **Phase 9a deployment** is the critical path: free-tier Linux VPS,
domain, deployment SSH key, TLS via Caddy, systemd services, nightly backup + restore drill,
Sentinel/Ops timers, then a clean-browser staging smoke. Beta target 2026-12-15
(hard cap 2026-12-19). Owner inputs block it — do not invent credentials or hosts.
Phase 8 (other Command Center projects) is deferred.
