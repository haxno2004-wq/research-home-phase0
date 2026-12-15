# Phase 2 — System Architecture & Folder Structure

## 2.1 The pattern: Hub-and-Spoke with a Plugin Contract

Every project (core 5 + all future ones) is a **module** — an independent folder with one
contract to the center: a `manifest.yaml` file and the `hub_sdk` logging calls.
The **hub** (FastAPI + SQLite + APScheduler + Streamlit UI) discovers modules, schedules
them, stores their logs/metrics, and renders everything on one dashboard.

```
                          ┌────────────────────────────────────────────┐
                          │                THE HUB (localhost)         │
                          │                                            │
  modules/m1_income ──────┤  FastAPI :8000   ← ingest logs/metrics     │
  modules/m2_trading ─────┤  APScheduler     ← cron from manifests     │
  modules/m3_content ─────┤  SQLite hub.db   ← agents, runs, events    │
  modules/m4_products ────┤  Streamlit :8501 ← the dashboard you see   │
  modules/m5_research ────┤  psutil          ← CPU/RAM per agent       │
  modules/m6_future ──────┤                                            │
        ▲                 └────────────────────────────────────────────┘
        │ copies of modules/_template via scripts/new_project.ps1
        │
   Ollama :11434 (LLM+embeddings) · SearXNG :8888 (search) · Windows Task Scheduler
   (starts the hub at login; APScheduler does all the day-to-day scheduling)
```

Key decisions:
- **One scheduler, not many.** Windows Task Scheduler only runs one thing: `start_hub.bat` at login. APScheduler inside the hub reads every module's cron and runs agents as child processes — so adding a project never touches the OS scheduler.
- **Agents talk to the hub over HTTP on 127.0.0.1 only** (token in `.env`). Nothing is exposed to your network.
- **SQLite with WAL mode** in `data/hub.db` + per-module artifact folders. Fast, zero-admin, easy to back up (it's one file).

## 2.2 Folder structure (the repo you'll build)

```
ai-command-center/
├── .env                        # secrets: hub token, broker keys, telegram token
├── .env.example                # template (committed)
├── pyproject.toml              # all deps (uv-managed)
├── start_hub.bat               # runs uvicorn + streamlit + scheduler, logs to logs/
├── hub/
│   ├── server.py               # FastAPI: /agents, /ingest, /analytics endpoints
│   ├── scheduler.py            # scans modules/*/manifest.yaml → APScheduler jobs
│   ├── db.py                   # SQLModel tables + daily rollup query
│   ├── registry.py             # manifest discovery & validation
│   ├── gatekeeper.py           # M2 paper→live promotion logic (reads trade stats)
│   ├── sdk.py                  # hub_sdk: Hub("m3_content").log()/metric()/run()
│   └── ui/
│       ├── app.py              # Streamlit multipage entrypoint
│       └── pages/              # overview, runs, analytics, trading, content,
│                               # products, research, resources, add_project
├── modules/
│   ├── _template/              # ← the plugin template (the scalability key)
│   │   ├── manifest.yaml
│   │   ├── agent.py            # def run(ctx): ... with hub_sdk wired in
│   │   ├── README.md
│   │   └── tests/test_agent.py
│   ├── m1_income/
│   ├── m2_trading/
│   ├── m3_content/
│   ├── m4_products/
│   └── m5_research/
├── data/                       # hub.db + artifacts (git-ignored)
│   ├── m2_trading/trades.db, equity_curve.csv, gate_status.json
│   ├── m3_content/renders/
│   └── m5_research/corpus/     # downloaded open-access corpus for originality checks
├── logs/
├── scripts/
│   ├── start_hub.bat
│   ├── new_project.ps1         # -Id m6_youtube → copies _template, patches manifest
│   └── backup.ps1              # nightly zip of data/ → OneDrive/external drive
└── tests/
```

## 2.3 The plugin contract (this is what makes future projects plug-and-play)

`manifest.yaml` — the ONLY thing the hub needs from a module:

```yaml
id: m3_content                    # unique, stable
name: Faceless Content Engine
version: 0.1.0
owner: personal
tags: [content, video]
schedule:                         # parsed straight into APScheduler
  - job: daily_pipeline
    cron: "0 9 * * *"             # 09:00 daily
    entrypoint: agent:run         # module-relative callable
    timeout_min: 45
    retry: 1
  - job: trend_refresh
    cron: "0 */6 * * *"
    entrypoint: agent:refresh_trends
    timeout_min: 10
dashboard:
  headline_metrics:               # shown as KPI cards
    - videos_published
    - render_minutes
  color: "#7c5cff"
tables:                           # module-owned tables auto-migrated by hub
  - content_jobs
```

Scaffolding a new project later = one command:
```powershell
scripts\new_project.ps1 -Id m6_newsletter
# → copies _template, rewrites ids, re-registers on next scheduler tick.
# Dashboard shows it automatically. Zero dashboard code changes, ever.
```

## 2.4 Hub API contract (localhost only, token auth)

| Endpoint | Method | Who calls | Purpose |
|---|---|---|---|
| `/agents/register` | POST | scheduler at boot | manifest → `agents` table |
| `/agents/{id}/heartbeat` | POST | every agent run | last_seen, status=running |
| `/agents/{id}/runs` | POST | agent finally | `{job, status: success\|failed\|running, started, finished, error}` |
| `/agents/{id}/events` | POST | agent anywhere | `{level: info\|warn\|error, message, data}` |
| `/agents/{id}/metrics` | POST | agent | `{key, value, unit}` (rolled into `metrics_daily`) |
| `/agents/{id}/logs?n=` | GET | Streamlit | last N events |
| `/analytics/daily` | GET | Streamlit | cross-project rollup |
| `/resources` | GET | Streamlit | psutil CPU/RAM per child process |

Agent-side SDK (what YOU write in every module — 4 calls, that's the whole API):

```python
from hub.sdk import Hub
hub = Hub("m3_content")          # loads .env, knows endpoint + token

def run():
    with hub.run("daily_pipeline"):            # auto heartbeats + run status
        hub.log("info", "fetching trends")
        ...
        hub.metric("videos_published", 3)
```

## 2.5 Core database schema (SQLite)

Hub-owned tables (built once, shared by all modules):
- `agents(id, name, version, tags, color, last_seen)`
- `runs(id, agent_id, job, status, started, finished, error)` — the Success/Failed/Running grid
- `events(id, agent_id, level, message, data_json, ts)`
- `metrics_daily(agent_id, date, key, value)` — powers cross-project charts

Module-owned tables (examples; each module migrates its own):
- M2: `trades`, `equity_curve`, `gate_status` — read directly by `hub/gatekeeper.py`
- M3: `content_jobs(topic, stage, output_path, platforms[])`
- M4: `ideas(date, source, score, brief_json, assets[][])`
- M5: `queries`, `manuscripts`, `originality_checks`, `submissions(status_history[])`

## 2.6 Dashboard pages (Streamlit multipage)

1. **Overview** — health cards per agent (● green run, ◐ running, ● red failed), today's run grid, headline metrics per module, hub CPU/RAM.
2. **Runs & Logs** — filterable event stream + run history, error highlighting.
3. **Analytics** — plotly: daily metric rollups across modules, 7/30-day trends, module contribution table.
4. **Trading** (M2) — equity curve, trade blotter, gate status banner (PASS/WATCH/FAIL).
5. **Content / Products / Research** (M3/M4/M5) — per-module work queues with approve/reject buttons (human-in-the-loop gates).
6. **Add Project** — runs `new_project.ps1`, shows the template docs.
7. **Resources** — per-process CPU/RAM, disk, last backup date.
