"""Tiny SDK for modules to feed the dashboard.

Usage inside any module:

    from core.hub import Hub

    hub = Hub("my_module")
    hub.event("info", "generated 3 drafts", {"drafts": 3})
    hub.metric("pages_published", 3)
    result = hub.run("daily-job", {"topic": "aviation"})
"""
import json

from core.database import bump_metric, record_event
from core.task_runner import run_project_task


class Hub:
    def __init__(self, module_id: str):
        self.module_id = module_id

    def event(self, level: str, message: str, data: dict | None = None):
        record_event(self.module_id, level, message, json.dumps(data or {}))

    def metric(self, key: str, value: float = 1):
        bump_metric(self.module_id, key, value)

    def run(self, task_name: str, payload: dict | None = None):
        return run_project_task(self.module_id, task_name, payload or {})
