"""Command Center surface of the Research Hub.

The full product runs as its own service (research_hub.app on :8001,
started via scripts/start_research_hub.ps1). This agent reports live,
real statistics from the research database — never fabricated numbers.
"""


def run(payload):
    from research_hub import db as research_db

    research_db.init_db()
    s = research_db.summary()
    in_pipeline = s["buckets"]["submitted"] + s["buckets"]["revision"]
    return {
        "message": (f"Research Hub online: {s['total_papers']} papers tracked, "
                    f"{in_pipeline} in the submission/review pipeline. "
                    f"Open the full product at http://127.0.0.1:8001"),
        "stats": {
            "total_papers": s["total_papers"],
            "by_status": s["by_status"],
            "buckets": s["buckets"],
            "has_demo_data": s["has_demo"],
        },
        "hub_url": "http://127.0.0.1:8001",
    }
