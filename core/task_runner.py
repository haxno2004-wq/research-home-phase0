from core.registry import get_plugin
from core.database import record_task

def run_module(module_id, payload=None):
    plugin = get_plugin(module_id)
    if not plugin:
        raise ValueError("Unknown module: " + str(module_id))
    try:
        result = plugin["run"](payload or {})
        message = str(result.get("message", "Completed"))
        record_task(module_id, "success", message[:1000])
        return {"ok": True, "result": result}
    except Exception as exc:
        record_task(module_id, "error", str(exc)[:1000])
        return {"ok": False, "error": str(exc)}
