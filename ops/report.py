"""Human- and machine-readable reports for the Ops Desk.

Reports contain target names, check titles, counts, severities and remediation
text only.  They never include credentials, cookies, file paths, user records or
manuscript content.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ops.models import now_iso


def build_report(store, config) -> dict:
    run = store.latest_run()
    agents = store.agent_runs(run["id"]) if run else store.recent_agent_runs(8)
    return {
        "generated_at": now_iso(),
        "target": config.target.name,
        "base_url_origin": config.target.base_url,
        "run": run,
        "agents": agents,
        "active_counts": store.active_counts(),
        "incidents": store.list_incidents("active", limit=30),
        "recent_notifications": store.recent_notifications(limit=10),
        "safety": (
            "Read-only checks; only Sentinel may create a verified backup, purge "
            "expired sessions/cache, rotate a log or run the operator-supplied "
            "bounded restart command. No code or research data is edited."
        ),
    }


def _incident_markdown(incident: dict) -> list[str]:
    lines = [
        f"### [{incident['severity'].upper()}] {incident['title']}",
        f"- Incident: #{incident['id']} | agent `{incident['agent']}` | "
        f"status `{incident['status']}` | occurrences {incident['occurrences']}",
        f"- First seen: {incident['first_seen']} | last seen: {incident['last_seen']}",
        f"- Observed: {incident['detail']}",
    ]
    if incident.get("remediation"):
        lines.append(f"- Next: {incident['remediation']}")
    lines.append("")
    return lines


def to_markdown(report: dict) -> str:
    run = report.get("run") or {}
    lines = [
        "# HAXNO Ops Desk  -  latest report",
        "",
        f"Target: **{report['target']}** | generated {report['generated_at']}",
        "",
    ]
    if run:
        lines += [
            f"Run: **{run.get('status', 'unknown').upper()}** | "
            f"trigger `{run.get('trigger', '')}` | "
            f"{run.get('started_at', '')} -> {run.get('finished_at', '')}",
            f"Summary: {run.get('summary', '')}",
            "",
        ]
    else:
        lines += ["No run has completed yet.", ""]

    lines += ["## Agents", "",
              "| Agent | Status | Checks | Error |",
              "|---|---|---|---|"]
    for agent in report.get("agents", []):
        lines.append(
            f"| {agent.get('agent', '')} | {agent.get('status', '')} | "
            f"{agent.get('checks', 0)} | "
            f"{(agent.get('error') or ' - ')[:120]} |")
    lines.append("")

    counts = report.get("active_counts", {})
    lines += ["## Active incidents", ""]
    if any(counts.values()):
        lines.append("Counts: " + ", ".join(
            f"{name}={count}" for name, count in counts.items() if count))
        lines.append("")
    incidents = report.get("incidents", [])
    if not incidents:
        lines += ["No active incidents.", ""]
    for incident in incidents:
        lines += _incident_markdown(incident)

    notifications = report.get("recent_notifications", [])
    if notifications:
        lines += ["## Recent notifications", ""]
        for item in notifications[:10]:
            lines.append(
                f"- {item.get('created_at', '')} | {item.get('kind', '')} | "
                f"{item.get('status', '')} via {item.get('channel', '')} | "
                f"{item.get('detail', '')}")
        lines.append("")

    lines += ["## Safety", "", report.get("safety", ""), ""]
    return "\n".join(lines)


def write_report(store, config) -> dict:
    report = build_report(store, config)
    directory = Path(config.report_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "latest_report.json"
    md_path = directory / "latest_report.md"
    json_tmp = json_path.with_suffix(".json.tmp")
    md_tmp = md_path.with_suffix(".md.tmp")
    json_tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False),
                        encoding="utf-8")
    md_tmp.write_text(to_markdown(report), encoding="utf-8")
    json_tmp.replace(json_path)
    md_tmp.replace(md_path)
    return {"json": json_path.name, "markdown": md_path.name,
            "generated_at": datetime.now(timezone.utc).isoformat(
                timespec="seconds")}
