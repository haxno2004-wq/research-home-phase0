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
Deployment templates and runbook: `deploy/` (templates only, not executed; no host or
credentials are assumed).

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
7. **Loopback only** until deployment. Never bind 0.0.0.0 in local development; the
   deployment templates keep the app on 127.0.0.1 behind Caddy.

## Commands (Git Bash on Windows)

```bash
./.venv/Scripts/python.exe -m pytest -q                  # full suite (199 tests, ~115 s)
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

### Automatic failover (the relay)

A limit, a crash or a machine that cannot start a CLI must not strand the round, so
**`scripts/relay.py`** drives the board when nobody is typing:

```bash
./.venv/Scripts/python.exe scripts/relay.py status      # board, attempts, launchers
./.venv/Scripts/python.exe scripts/relay.py --once      # one cycle
./.venv/Scripts/python.exe scripts/relay.py --loop --interval 900
```

Each cycle it reads the board and does exactly one thing, then says which:

| Board says | Relay does | Exit |
|---|---|---|
| `Pen: opencode` | runs the configured launcher with the task prompt | 0 clean, 4 limit, 3 unavailable, 2 error |
| `Pen: freebuff` | runs its configured CLI; if none is available, writes `.handoff/NEXT_PROMPT.txt` (a wake card), then hands a stale turn to opencode when its launcher works | same worker outcome codes; 3 when waiting on a person |
| `Pen: none` | nothing — the owner picks the task | 0 |

The verdict comes from the launcher's own output, not from hope: `usage limit`,
`rate limit`, `quota`, `429`, `402`, `credits` → **limit** (pen moves to the other
agent, finding recorded with the quoted evidence); `not compatible with the version
of Windows`, `command not found` → **unavailable** — even when the process exits 0.
A limit or an unavailable worker is never retried blindly: the pen moves instead.

Default launchers live in `.handoff/relay.json` (git-ignored, per machine):

- **opencode**: `opencode run {prompt}` (installed globally, v1.19.6).
- **Freebuff**: `python scripts/freebuff_driver.py --prompt-file {prompt_file}
  --timeout 3300 --transcript .handoff/freebuff-last-session.log`. Freebuff 0.2.38
  has no initial-prompt or JSON flag; the stdlib driver starts the real interactive
  CLI, waits for its input prompt, sends the task from a UTF-8 temp file
  (`{prompt_file}` avoids Windows command-line length and quoting), and watches
  Freebuff's own `chat-messages.json` for the last assistant turn with
  `isComplete: true`. A turn only counts when it also records a non-null
  `completionTime` and `run-state.json` is not an error; `isComplete` alone is
  not enough, and the driver never scans the screen for generic words like
  "rate limit" because the agent's own review text can contain them. It never
  invents a result: signed-out, interrupted, failed or timed-out runs return
  non-zero. The driver passes `--trust-agents` by default;
  the repo `.agents/` folder only contains the `frontend-design` skill.
  **Freebuff's free allowance is limited** (observed 5 free hours/day in limited
  mode), not unlimited. `freebuff login` is manual and the session can expire; the
  relay reports "not signed in" as **unavailable** and fails over instead of
  retrying.

Override either launcher per run with `--launcher agent=cmd`. **If opencode ever reports the stub-postinstall
error, reinstall with `npm install -g opencode-ai --allow-scripts=opencode-ai`**: npm's
install-scripts allowlist silently skips the postinstall that fetches the real binary,
leaving a 479-byte file that Windows then describes as "not compatible".

Safety rails: **`.handoff/PAUSE`** stops every cycle (delete it to resume); the same
task is launched at most `--max-attempts` (3) times with `--cooldown` (600 s) between
attempts; a takeover tells the incoming agent to run `git status` first, because the
previous agent may have stopped mid-change; `--dry-run` prints the plan and writes
nothing. Runtime state, log and wake card live in `.handoff/` (git-ignored).

`./scripts/relay_task.ps1 install` puts a shortcut in the Startup folder and starts
**`HAXNO-AgentRelay`** immediately: a windowless `relay.py --loop`, one cycle every
15 minutes, whose pid is recorded in `.handoff/loop.pid`. `status`, `run` and
`uninstall` manage it — uninstall stops that recorded pid only (never by name) and
then removes the shortcut. An empty or owner-parked board is a no-op, so a cycle only
spends work when a worker is queued. A Task Scheduler entry was tried first: it
registers and reports success but stays `Queued` forever on this machine, so it is
not used.

**After editing `relay.py`, restart the loop** (`relay_task.ps1 uninstall` then
`install`): the running process keeps the module it loaded, so a change is invisible
until it restarts.

**Both agents, every turn:** if a task is going to outlast a normal turn, write a
`note` so the board timestamp stays fresh — the relay treats a silent pen as stalled
and hands the work to the other agent after 90 minutes.

A round whose `Waiting on` line starts with **owner** is *parked*, not stalled: the
relay will never take it over, so a task blocked on the human can sit for days.
Exception: a task whose **first word** is **review**, **re-review**, **verify** or
**audit** still runs, because reviewing owner-blocked templates does not need the
missing inputs. A deployment task that merely mentions `verify` later in its text
stays parked. After a clean run the relay re-reads the board and leaves a worker's
own handover intact, so the round is never advanced twice.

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
