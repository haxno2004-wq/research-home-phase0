# <Module Name> — new project template

This folder is copied by `scripts\new_project.ps1 -Id <new_id>` to create a new
monitored module. The Command Center discovers it automatically.

## Make it yours (3 steps)

1. `manifest.json` — set `id`, `name`, `description`, the `entrypoint`, and any
   cron `schedule` entries (5-field cron, IST).
2. `agent.py` — implement `run(payload)`; return a dict with a `message` key.
3. Restart the dashboard/API (or scheduler) — the module appears on its own.

## Rules of the house

- Always call `run(payload)` — it is the single entry point for manual and scheduled runs.
- Emit progress with `core.hub.Hub(id).event(...)` and `...metric(...)`.
- Never raise past `run()` for expected failures; return `{"message": ..., "error": ...}`.
- Keep artifacts under `data/<module_id>/` and `outputs/<module_id>/`.
- Paper-only for anything financial; human approval before anything is published.
