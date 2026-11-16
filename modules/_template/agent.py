"""Entry point for a new module.

The hub calls run(payload) for every schedule entry in manifest.json and for
every manual "Run" from the dashboard/API. Always return a dict with a
"message" key — it is what the dashboard and task history display.

Use the hub SDK to log fine-grained events and metrics:

    from core.hub import Hub
    hub = Hub("my_new_module")
    hub.event("info", "did something", {"items": 3})
    hub.metric("items_processed", 3)
"""


def run(payload):
    topic = str(payload.get("topic", "new module")).strip()
    return {
        "message": "My New Module ran successfully.",
        "topic": topic,
        "next_steps": [
            "Replace this scaffold with your real workflow.",
            "Return a dict with a 'message' key so the dashboard shows it.",
        ],
    }
