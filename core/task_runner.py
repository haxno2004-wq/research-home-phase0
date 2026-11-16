from core.registry import get_plugin
from core.database import record_task, record_event


def run_project_task(project_id, task_name, payload=None):
    """Canonical entry point for every module run (dashboard, API, scheduler).

    Records a task_runs row and an event either way, so the dashboard always
    reflects what happened. Never raises for module errors; raises only for
    unknown modules so callers can show a 404.
    """
    plugin = get_plugin(project_id)
    if not plugin:
        raise ValueError("Unknown module: " + str(project_id))
    try:
        result = plugin.run(payload or {})
        message = str(result.get("message", "Completed"))
        record_task(project_id, task_name, "success", message[:1000])
        record_event(project_id, "info", f"{task_name}: {message[:200]}")
        return {"ok": True, "result": result}
    except Exception as exc:  # noqa: BLE001 - module errors are data, not crashes
        record_task(project_id, task_name, "error", str(exc)[:1000])
        record_event(project_id, "error", f"{task_name}: {str(exc)[:200]}")
        return {"ok": False, "error": str(exc)}


def run_module(module_id, payload=None):
    """Back-compat wrapper used by the starter dashboard."""
    return run_project_task(module_id, "starter", payload)
