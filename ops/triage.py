"""Optional free-tier AI triage  -  advisory text only, hard-capped.

The model never decides whether to act, never receives credentials, cookies,
manuscript text, usernames or file paths, and never produces executable
commands.  Its output is stored next to the incident and labelled as advisory.
If no free provider is configured the desk continues without it.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ops.models import sanitize

SYSTEM = (
    "You are an SRE triage assistant for a small private research web app. "
    "You do not execute actions and you do not invent facts. Be concise and "
    "explicit about uncertainty. Never propose editing data, code, credentials "
    "or running offensive tests. Return plain text with: likely impact (one "
    "sentence), one safe verification step, and whether a human should act now."
)


def _cached(store, fp: str) -> dict | None:
    cached = store.get_ai_triage(fp)
    if not cached:
        return None
    return {"enabled": True, "used": True, "cached": True,
            "provider": cached.get("provider", ""),
            "summary": cached.get("summary", "")}


def triage_incident(store, config, incident: dict, event: str) -> dict:
    if not config.ai.enabled:
        return {"enabled": False, "used": False}
    if event not in ("opened", "escalated", "reopened"):
        return {"enabled": True, "used": False}
    if incident.get("severity") not in ("high", "critical"):
        return {"enabled": True, "used": False}

    fp = incident["fingerprint"]
    cached = _cached(store, fp)
    if cached:
        return cached

    since = (datetime.now(timezone.utc) - timedelta(hours=1)
             ).isoformat(timespec="seconds")
    if store.count_ai_since(since) >= config.ai.max_per_hour:
        return {"enabled": True, "used": False,
                "detail": "hourly AI triage cap reached"}

    prompt = f"""Incident for a private research web application.
Agent: {incident['agent']}
Severity: {incident['severity']}
Check: {incident['title']}
Observed: {sanitize(incident.get('detail', ''), limit=700)}
Existing remediation guidance: {sanitize(incident.get('remediation', ''), limit=500)}
Return only the three requested parts. Advisory only.
"""
    try:
        from core.ai_router import generate
        result = generate(prompt, system=SYSTEM, timeout=30)
    except Exception as exc:  # noqa: BLE001 - triage must never stop monitoring
        return {"enabled": True, "used": False,
                "detail": f"triage unavailable: {type(exc).__name__}"}
    if not result.get("success") or not result.get("text"):
        return {"enabled": True, "used": False,
                "detail": "no free AI provider configured or reachable"}
    summary = sanitize(result["text"], limit=1200)
    store.save_ai_triage(fp, result.get("provider", ""), summary)
    return {"enabled": True, "used": True, "cached": False,
            "provider": result.get("provider", ""), "summary": summary}
