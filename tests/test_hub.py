from core.hub import Hub
from core.database import recent_events, metrics_summary


def test_hub_event_and_metric_roundtrip():
    hub = Hub("income")
    hub.event("info", "test event", {"count": 2})
    hub.metric("test_metric", 2)
    hub.metric("test_metric", 1)
    events = recent_events(module_id="income", limit=5)
    assert any("test event" in e["message"] for e in events)
    summary = metrics_summary(days=7)
    match = [m for m in summary if m["module_id"] == "income" and m["key"] == "test_metric"]
    assert match and match[0]["total"] == 3.0


def test_hub_run_delegates_to_task_runner():
    hub = Hub("content")
    result = hub.run("hub-test", {"topic": "y"})
    assert result["ok"] is True
