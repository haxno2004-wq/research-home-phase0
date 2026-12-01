# Ops Desk - autonomous monitoring with sub-agents

The Ops Desk is the free, local operations layer for HAXNO Research Hub. It runs
a deterministic **master agent** plus four narrow **sub-agents**, stores its own
state in `data/ops.db`, and notifies the owner through a local log by default.
It is standard-library only, costs Rs 0 per month, and never needs a paid AI
fallback.

It is deliberately **not** an unrestricted autonomous programmer. No agent may
edit code, schema, configuration, papers, documents or user records. The only
component allowed to change anything is the existing
[`research_hub.sentinel`](SENTINEL.md) watchdog, and only its documented
allow-list (verified backup, expired-session/cache purge, log rotation, bounded
restart).

## Architecture

```
                    +-----------------------------+
                    |        Master agent         |
                    |  dedupe / escalate / notify |
                    |  resolve / digest / audit   |
                    +--------------+--------------+
                                   |
        +----------------+---------+---------+----------------+
        |                |                   |                |
  +-----+------+   +-----+------+     +------+-----+   +------+-------+
  |  sentinel  |   |    flow    |     |  security  |   |  data_guard  |
  | self-heal  |   | journey    |     | defensive  |   | read-only DB |
  | (wraps     |   | + latency  |     | headers,   |   | schema, FKs, |
  | Sentinel)  |   | + CSRF     |     | auth, TLS  |   | backups, log |
  +-----+------+   +-----+------+     +------+-----+   +------+-------+
        |                |                   |                |
        +----------------+---------+---------+----------------+
                                   |
                     research_hub.sentinel (only writer)
                     /healthz, /api, SQLite, logs
```

Every agent returns checks. The master fingerprints `(agent, check, target)`,
opens or updates an incident, applies the severity threshold and re-notification
window, optionally attaches **advisory** AI text, and records every transition
in `data/ops.db`. Two consecutive healthy checks resolve an incident.

## Agents

| Agent | Default cadence | What it does | Can it write? |
|---|---|---|---|
| `sentinel` | 300 s | Wraps `research_hub.sentinel.run_check`: health, SQLite integrity, disk, backup freshness, expired-session/cache purge, log rotation, bounded restart | Yes, allow-listed self-heal only |
| `flow` | 300 s | Loads the SPA and static assets, checks `/healthz`, public auth state, monitor login, summary, paper list, sentinel status, CSRF logout and latency | No |
| `security` | 3600 s | CSP and security headers, cookie flags, unauthenticated API boundary, CSRF canary, researcher/admin boundary, accidental file exposure, TLS expiry, Python runtime | No |
| `data_guard` | 900 s | Read-only schema, `foreign_key_check`, orphan rows, newest backup opens cleanly, recent traceback count | No |
| `master` | every run | Deduplicate, open/escalate/reopen, notify, resolve, digest, audit | Ops state only |

The security agent is a **defensive configuration tester**, not a penetration
test. It never fuzzes, exploits, brute-forces, scans a third party or sends
payloads. All requests are locked to the configured origin and host allow-list,
redirects to another origin are refused, and TLS verification is never disabled.

## Safety contract

Automatic:

- create a verified SQLite backup when the newest one is missing or stale;
- delete **expired** sessions and **expired** search-cache rows only;
- rotate the application log when it exceeds the size limit;
- run an operator-supplied restart command after repeated health failures,
  within the threshold, cooldown and daily cap;
- record incidents and send notifications.

Never:

- edit code, configuration, schema, papers, documents, notes or user records;
- delete research data or old backups;
- call an AI provider to decide or execute an action;
- auto-deploy, patch, or invent a fix;
- expose a write or restart action through the web;
- scan Google Scholar, ResearchGate or any host outside the allow-list;
- claim unlimited free usage, or fall back to a paid provider.

The restart path is **off by default**. It needs both `RH_OPS_ALLOW_RESTART=true`
and a tested `RH_RESTART_CMD`; keep it off until the service runs under
Task Scheduler or systemd. Do not run standalone Sentinel and the Ops Sentinel
schedule at the same time without accounting for duplicate restart attempts.

## Setup

From the project root, inside the existing virtual environment:

```powershell
.\.venv\Scripts\python.exe -m ops config
.\.venv\Scripts\python.exe -m ops check --force
```

Copy the example configuration only if you need to change cadences, thresholds,
the target or the alert policy:

```powershell
Copy-Item ops\config.example.json ops\config.json
```

`ops/config.json` is git-ignored. It holds **no secrets**. Secrets and paths are
environment variables, normally in `.env` (also git-ignored):

```dotenv
RH_OPS_BASE_URL=http://127.0.0.1:8001
RH_OPS_ALLOWED_HOSTS=127.0.0.1,localhost
RH_OPS_MONITOR_USER=ops-monitor
RH_OPS_MONITOR_PASSWORD=use-a-unique-password
RH_OPS_NOTIFY=log
RH_OPS_MIN_SEVERITY=high
```

Create a dedicated **researcher** monitor account, never the administrator:

1. Sign in as the administrator.
2. Open **Administration -> Invite a researcher**, create a one-time code and
   share it through your own channel (no email is sent).
3. Register the monitor account with that code.
4. Put its username and password in `.env`.

Missing monitor credentials are not an error: authenticated checks are reported
as `skip`. Do not reuse a personal account, and do not give the monitor
administrator rights - the role-boundary check needs a non-admin account.

## Commands

| Command | Purpose |
|---|---|
| `python -m ops check` | Run the agents that are due |
| `python -m ops check --force` | Run every enabled agent now |
| `python -m ops check --agent security` | Run one agent now |
| `python -m ops check --due` | Explicit alias for the default due run |
| `python -m ops check --json` | Machine-readable result (ASCII-safe) |
| `python -m ops loop` | Long-running scheduler (default tick 30 s) |
| `python -m ops status` | Latest run, agent states, active incident counts |
| `python -m ops incidents` | List active incidents |
| `python -m ops incidents --status all` | Include resolved incidents |
| `python -m ops ack ID --note "..."` | Acknowledge an incident |
| `python -m ops resolve ID --note "..."` | Resolve an incident manually |
| `python -m ops report` | Write `data/ops/latest_report.{json,md}` |
| `python -m ops notify-test` | Dry-run the configured channel |
| `python -m ops notify-test --confirm` | Actually send the test |
| `python -m ops prune --days 30` | Delete old operational rows |
| `python -m ops config --json` | Show the sanitized configuration |

Exit codes: `0` healthy/idle/locked, `1` warning or critical, `2` error or
invalid configuration. A scheduler can alert on a non-zero exit, but the master
notification is the primary channel.

## Scheduling

Use **one** scheduler. Do not run both `ops loop` and a frequent `ops check`
task.

### Windows Task Scheduler

Create one task with:

- Program: `D:\OPEN\HAXNO_AI_Command_Center\.venv\Scripts\python.exe`
- Arguments: `-m ops check`
- Start in: `D:\OPEN\HAXNO_AI_Command_Center`
- Trigger: every 5 minutes, indefinitely

`check` uses the lease in `data/ops.db`, so an overlapping task exits with
`locked` instead of running twice. A long-running alternative is one task at
logon with arguments `-m ops loop`; set "Restart if the task fails" and do not
add a second schedule.

### Linux VPS (later deployment)

`/etc/systemd/system/haxno-ops.service`:

```ini
[Unit]
Description=HAXNO Ops Desk scheduler
After=network-online.target haxno-research-hub.service

[Service]
Type=simple
User=haxno
WorkingDirectory=/opt/haxno-research-hub
EnvironmentFile=/opt/haxno-research-hub/.env
ExecStart=/opt/haxno-research-hub/.venv/bin/python -m ops loop --tick 30
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then `sudo systemctl daemon-reload && sudo systemctl enable --now haxno-ops`.
Keep the research app's own service and the Ops service separate. The restart
command for Sentinel must match the real service name before you enable it.

## Notifications

Default: `logs/ops_notifications.log` (JSONL, local only). Nothing leaves the
machine until you opt in.

| Channel | Required environment | Notes |
|---|---|---|
| `log` | none | Default; append-only JSONL |
| `ntfy` | `RH_OPS_NOTIFY=ntfy`, `RH_OPS_NTFY_TOPIC` | Free ntfy.sh topic; treat the topic as a secret and use a random value |
| `telegram` | `RH_OPS_NOTIFY=telegram`, `RH_OPS_TELEGRAM_BOT_TOKEN`, `RH_OPS_TELEGRAM_CHAT_ID` | Free bot API; no paid tier |
| `webhook` | `RH_OPS_NOTIFY=webhook`, `RH_OPS_WEBHOOK_URL` | HTTPS endpoint you control; loopback HTTP allowed |

Every external attempt is also appended to the local JSONL, so a failed send
never loses the alert. Messages contain check titles, counts, sanitized detail
and remediation text only - never passwords, cookies, tokens, usernames,
manuscripts or research records. Notification severity is at least
`RH_OPS_MIN_SEVERITY` (default `high`); re-notification is limited by
`renotify_hours` (default 6). Resolutions are always sent for incidents that
were previously notified.

Try it without sending anything:

```powershell
.\.venv\Scripts\python.exe -m ops notify-test
```

## Optional AI triage

Off by default. When `RH_OPS_AI_TRIAGE=true`, only high/critical incidents on
open, escalation or reopen are sent to the existing free-provider router
(`core/ai_router.py`, fixed order, no paid fallback). It is hard-capped at
`max_per_hour` (default 4), cached per fingerprint, and stored as **advisory
text**. It never chooses an action, edits data or receives credentials.

If no free provider is configured, the desk continues normally without triage.
Do not describe the free tiers as unlimited; quotas and provider terms can
change.

## Data and retention

- `data/ops.db` - runs, incidents, notification attempts, audit, AI advisories.
- `data/ops/latest_report.json` and `.md` - latest snapshot, no local paths or
  secrets.
- `logs/ops.log` - append-only operational log.
- `logs/ops_notifications.log` - local notification fallback.

The Ops database is separate from `data/research_hub.db`. Reports contain only
counts, check names, sanitized messages and remediation text. `prune` keeps 30
days by default and at least 365 days of audit rows.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_ops.py -q
.\.venv\Scripts\python.exe -m pytest -q
node --check research_hub\static\app.js
```

The unit tests use temporary databases and a local fake HTTP server on
127.0.0.1; they never contact the internet. For a live smoke, run the app on an
isolated database and port with a dedicated monitor account, then:

```powershell
$env:RH_OPS_BASE_URL = "http://127.0.0.1:8017"
$env:RH_OPS_ALLOWED_HOSTS = "127.0.0.1"
$env:RH_OPS_DB = "$env:TEMP\rh_ops_smoke\ops.db"
# ... path overrides from .env.example ...
.\.venv\Scripts\python.exe -m ops check --force
.\.venv\Scripts\python.exe -m ops status
```

Expected on a first isolated run: flow and security pass, data guard passes,
and Sentinel reports a `backup` warning because it created the first verified
backup. That is a real self-heal action, not a fabricated metric.

## Limitations

- It is monitoring, not a WAF, IDS, SIEM or guaranteed uptime service.
- It sees the configured origin and the local database/logs only.
- It cannot patch the OS, the Python runtime, dependencies or the reverse proxy.
- Free notification and AI providers can change quotas or terms; keep the
  local log as the source of truth.
- The public deployment still needs a VPS, domain, SSH key, TLS certificate and
  a free OpenAlex key where applicable.
- ORCID's public API remains non-commercial under its terms; review it before a
  commercial launch.

## Troubleshooting

| Symptom | Action |
|---|---|
| `target host ... is not in allowed_hosts` | Add the exact hostname to `RH_OPS_ALLOWED_HOSTS`; do not widen it to a wildcard |
| `another Ops Desk run is active` | Wait for the lease TTL; inspect `ops.log`; never delete the lock blindly |
| Monitor login rejected or throttled | Check the dedicated account; do not probe the login throttle |
| `notification ... failed` | The alert is still in `logs/ops_notifications.log`; fix the channel and re-send a test |
| `security.exposure` critical | Keep `.env`, `data/`, `.git` outside the web root; do not silence the check |
| Backup warning repeats | Confirm the backup directory is writable and the schedule runs; check `data/backups` |
| AI triage unavailable | Expected without a free key; monitoring continues, and no paid fallback is used |
