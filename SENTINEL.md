# Sentinel — local operations watchdog

Sentinel is the free, local monitoring layer for HAXNO Research Hub. It is
deliberately **deterministic**: no model decides whether to restart the service
or touch data. It costs ₹0, uses only the Python standard library and runs
outside the web process, so it can still act when the app is unhealthy.

## Safety contract

Sentinel Layer 1 may automatically:

- create a consistent, verified SQLite backup when the latest one is missing or
  older than the freshness window;
- delete **expired** sessions and **expired** search-cache rows only;
- rotate the application log when it exceeds the size limit;
- run a restart command that **you** supply, after repeated health failures,
  with a failure threshold, cooldown and daily cap.

Sentinel never:

- edits code, configuration, database schema, papers, documents, notes or users;
- deletes real research data or old backups;
- calls an AI provider or transmits manuscripts, emails, names or tokens;
- auto-deploys, applies patches, or invents fixes;
- exposes a write/restart action through the web UI. Settings is read-only.

If no restart command is configured, a failed health check is recorded as
critical and left for a human. That is intentional.

## What is checked

| Check | Healthy signal | Automatic action |
|---|---|---|
| Service | `GET /healthz` returns HTTP 200 and `status: ok` | Restart after 3 consecutive failures, if configured |
| Database | SQLite `PRAGMA quick_check` returns `ok` | None — report only |
| Disk | Free space above threshold (default 500 MB) | None — report only |
| Backup | Latest `data/backups/research_hub_*.db` within 48 h | Create and verify a new backup |
| Cleanup | No expired sessions/cache | Delete expired rows only |
| Logs | App log below rotation size (default 5 MB) | Rotate to `.1` |

The `/healthz` endpoint exposes only service status, version, database check,
disk free space, uptime and time. It contains no user data, file paths, tokens,
paper counts or messages.

## Commands

Run from the project root:

```powershell
# One check (exit 0 healthy, 1 warning, 2 critical)
.\.venv\Scripts\python.exe -m research_hub.sentinel check

# Human-readable status of the last stored run
.\.venv\Scripts\python.exe -m research_hub.sentinel status

# Create and verify a backup now
.\.venv\Scripts\python.exe -m research_hub.sentinel backup

# Run forever (minimum interval is 30 seconds)
.\.venv\Scripts\python.exe -m research_hub.sentinel loop --interval 300
```

On Linux the same commands use `.venv/bin/python`.

Useful flags: `--db`, `--sentinel-db`, `--backup-dir`, `--health-url`,
`--restart-cmd`, `--min-free-mb`, `--backup-max-age-hours`, `--json`.

## Configuration

Set these in `.env` (see `.env.example`) or pass the matching CLI flags:

| Variable | Default | Meaning |
|---|---|---|
| `RH_SENTINEL_DB` | `data/sentinel.db` | Incident/run log (separate from research data) |
| `RH_BACKUP_DIR` | `data/backups` | Verified SQLite backups |
| `RH_HEALTH_URL` | `http://127.0.0.1:8001/healthz` | Health probe |
| `RH_RESTART_CMD` | empty | JSON array restart command |
| `RH_SENTINEL_FAIL_THRESHOLD` | `3` | Consecutive failures before restart |
| `RH_SENTINEL_RESTART_COOLDOWN_MIN` | `30` | Minimum minutes between attempts |
| `RH_SENTINEL_MAX_RESTARTS_PER_DAY` | `2` | Hard daily cap |
| `RH_SENTINEL_BACKUP_MAX_AGE_HOURS` | `48` | Backup freshness window |
| `RH_SENTINEL_MIN_FREE_MB` | `500` | Disk warning threshold |
| `RH_SENTINEL_LOG_ROTATE_BYTES` | `5242880` | Log rotation size |
| `RH_APP_LOG` | `logs/research_hub.log` | Log file to rotate (optional) |

Restart commands are **not** run through a shell. Prefer a JSON array:

```dotenv
# Linux systemd deployment
RH_RESTART_CMD=["sudo","systemctl","restart","haxno-research-hub"]
```

The deploying user must have a narrowly scoped sudo rule for that one command.
Never grant unrestricted sudo to the watchdog.

## Scheduling

### Linux (systemd timer, recommended for the VPS)

`/etc/systemd/system/haxno-sentinel.service`:

```ini
[Unit]
Description=HAXNO Research Hub Sentinel check
After=haxno-research-hub.service

[Service]
Type=oneshot
User=haxno
WorkingDirectory=/opt/haxno-research-hub
ExecStart=/opt/haxno-research-hub/.venv/bin/python -m research_hub.sentinel check
```

`/etc/systemd/system/haxno-sentinel.timer`:

```ini
[Unit]
Description=Run HAXNO Sentinel every 5 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
Persistent=true

[Install]
WantedBy=timers.target
```

Enable with:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now haxno-sentinel.timer
systemctl list-timers haxno-sentinel.timer
```

### Windows (local development)

Use PowerShell's scheduled-task cmdlets (Task Scheduler GUI also works). This
runs five minutes from now and repeats every five minutes:

```powershell
$root = "D:\OPEN\HAXNO_AI_Command_Center"
$action = New-ScheduledTaskAction `
  -Execute "$root\.venv\Scripts\python.exe" `
  -Argument "-m research_hub.sentinel check" `
  -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) `
  -RepetitionInterval (New-TimeSpan -Minutes 5) `
  -RepetitionDuration ([TimeSpan]::MaxValue)
Register-ScheduledTask -TaskName "HAXNO Research Hub Sentinel" `
  -Action $action -Trigger $trigger `
  -Description "Local deterministic watchdog for HAXNO Research Hub" -Force
```

Remove it with:

```powershell
Unregister-ScheduledTask -TaskName "HAXNO Research Hub Sentinel" -Confirm:$false
```

By default the task runs only while you are signed in; that is acceptable for
local development. Its history is in `data/sentinel.db` and Task Scheduler's
"Last Run Result". No scheduler is installed automatically.

## Storage and privacy

- Run history and incidents: `data/sentinel.db` (never stored in the research
  database).
- Backups: `data/backups/research_hub_<UTC timestamp>.db`, verified with
  `PRAGMA quick_check` after copying.
- Old backups are **not** deleted automatically. Remove them manually after
  confirming a newer restore works.
- No content from papers, documents, notes, profiles, sessions or emails is
  copied into the incident log. Messages contain check names, counts and
  provider/health details only.
- The watchdog makes no outbound network request except to your configured
  health URL (localhost by default).

## Status in the app

Settings → **System health** reads `/api/sentinel/status` and shows:

- last run status and summary;
- disk free and latest backup age;
- the five most recent incidents/actions;
- the exact command to run.

This panel is read-only. It never starts a check or a restart from the browser.

## Layer 2 / Layer 3 (not yet enabled)

The approved plan reserves two optional layers:

- **Layer 2** — nightly test suite, dependency/version report, and a restore
  drill into a temporary database. Deterministic, ₹0.
- **Layer 3** — optional free-tier AI triage of **sanitised error signatures
  only**, hard-capped, producing proposals for human approval. Disabled by
  default; no paid fallback.

Neither layer may auto-edit code or research data. They will only be added after
Layer 1 has run reliably through the beta.
