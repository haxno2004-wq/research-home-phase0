"""Master agent  -  deterministic aggregation, dedupe and notification decisions.

The master does not execute fixes.  It turns sub-agent checks into a single
incident stream: open/reopen/escalate on failures, auto-resolve after a run of
healthy checks, notify only within the configured severity threshold and
re-notification window, and optionally attach sanitised advisory text from a
free-tier model.  All state transitions are audited in ``data/ops.db``.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ops.models import (SEVERITY_ORDER, Check, fingerprint, now_iso,
                        parse_iso, sanitize, worst_severity)
from ops.triage import triage_incident


class MasterAgent:
    name = "master"

    def __init__(self, store, notifier, config):
        self.store = store
        self.notifier = notifier
        self.config = config

    def decide(self, results, now: datetime | None = None) -> dict:
        current = now or datetime.now(timezone.utc)
        summary = {
            "opened": 0, "reopened": 0, "updated": 0, "escalated": 0,
            "resolved": 0, "notified": 0, "notification_failed": 0,
            "ai_used": 0, "agent_errors": 0,
            "max_severity": "info",
            "incidents": [],
        }
        for result in results:
            checks = list(result.checks)
            if result.error:
                summary["agent_errors"] += 1
                checks.append(Check(
                    key="agent.error",
                    title=f"{result.agent} agent failed",
                    status="fail",
                    severity="high",
                    detail=sanitize(result.error),
                    remediation="Inspect logs/ops.log and run the agent manually; "
                                "monitoring is blind until it succeeds.",
                ))
            for item in checks:
                if item.status == "skip":
                    continue
                fp = fingerprint(result.agent, item.key,
                                 self.config.target.name)
                if item.status == "ok":
                    state = self.store.record_check(
                        fp, "ok",
                        resolve_after_ok=self.config.thresholds.resolve_after_ok)
                    if state.get("resolved"):
                        summary["resolved"] += 1
                        self._send_resolution(state["resolved"])
                    continue

                incident, event = self.store.upsert_incident(
                    agent=result.agent,
                    check_key=item.key,
                    target=self.config.target.name,
                    severity=item.severity,
                    title=item.title,
                    detail=item.detail,
                    remediation=item.remediation,
                    evidence=item.evidence,
                )
                self.store.record_check(
                    fp, item.status,
                    resolve_after_ok=self.config.thresholds.resolve_after_ok)
                summary[event] = summary.get(event, 0) + 1
                summary["incidents"].append({
                    "id": incident["id"],
                    "event": event,
                    "severity": item.severity,
                    "title": item.title,
                    "agent": result.agent,
                })
                summary["max_severity"] = self._worse(
                    summary["max_severity"], item.severity)
                if self._should_notify(incident, event, current):
                    self._notify(incident, event, summary)

        digest = self.maybe_digest(current)
        if digest.get("sent"):
            summary["notified"] += 1
            summary["digest"] = digest
        summary["status"] = self._run_status(summary["max_severity"])
        return summary

    # ---------- decisions ----------

    def _should_notify(self, incident: dict, event: str,
                       now: datetime) -> bool:
        settings = self.config.notifications
        severity = incident["severity"]
        if SEVERITY_ORDER.get(severity, 0) < SEVERITY_ORDER[
                settings.min_severity]:
            return False
        if event in ("opened", "reopened", "escalated"):
            return True
        if incident.get("status") == "acknowledged":
            return False
        last = parse_iso(incident.get("last_notified_at", ""))
        if last is None:
            return True
        return now - last >= timedelta(hours=settings.renotify_hours)

    def _notify(self, incident: dict, event: str, summary: dict) -> None:
        triage = triage_incident(self.store, self.config, incident, event)
        if triage.get("used"):
            summary["ai_used"] += 1
        severity = incident["severity"]
        title = f"[{severity.upper()}] {incident['title']}"
        lines = [
            f"Agent: {incident['agent']} | Target: {self.config.target.name}",
            f"Observed: {sanitize(incident.get('detail', ''), limit=900)}",
        ]
        if incident.get("remediation"):
            lines.append(f"Next: {sanitize(incident['remediation'], limit=600)}")
        lines.append(
            f"Incident #{incident['id']} | {event} | "
            f"occurrences {incident['occurrences']} | "
            f"first seen {incident['first_seen']}")
        if triage.get("used") and triage.get("summary"):
            provider = triage.get("provider") or "free model"
            lines.append(
                f"AI advisory ({provider}, free tier  -  verify before acting): "
                f"{triage['summary']}")
        message = "\n".join(lines)
        result = self.notifier.send(
            title, message, severity, incident_id=incident["id"],
            kind="incident")
        self.store.record_notification(
            incident_id=incident["id"], kind="incident", severity=severity,
            channel=result.get("channel", self.notifier.channel),
            status=result.get("status", "unknown"),
            detail=result.get("detail", ""))
        if result.get("status") in ("sent", "logged", "failed"):
            self.store.mark_incident_notified(incident["id"])
        if result.get("status") in ("sent", "logged"):
            summary["notified"] += 1
        elif result.get("status") == "failed":
            summary["notification_failed"] += 1

    def _send_resolution(self, incident: dict) -> None:
        if int(incident.get("notify_count", 0)) <= 0:
            return
        severity = incident.get("severity", "info")
        title = f"[RESOLVED] {incident['title']}"
        message = (
            f"Agent: {incident['agent']} | Target: {self.config.target.name}\n"
            f"Recovered after {incident.get('resolution_note', 'healthy checks')}.\n"
            f"Incident #{incident['id']} | was {severity} | "
            f"occurrences {incident.get('occurrences', 0)}")
        result = self.notifier.send(
            title, message, "info", incident_id=incident["id"],
            kind="resolution", force=True)
        self.store.record_notification(
            incident_id=incident["id"], kind="resolution", severity=severity,
            channel=result.get("channel", self.notifier.channel),
            status=result.get("status", "unknown"),
            detail=result.get("detail", ""))

    def maybe_digest(self, now: datetime | None = None) -> dict:
        settings = self.config.notifications
        if settings.digest_hour_utc < 0:
            return {"sent": False, "detail": "digest disabled"}
        current = now or datetime.now(timezone.utc)
        if current.hour < settings.digest_hour_utc:
            return {"sent": False, "detail": "before digest hour"}
        today = current.date().isoformat()
        if self.store.get_state("digest_last_date", "") == today:
            return {"sent": False, "detail": "already sent today"}
        incidents = self.store.list_incidents("active", limit=50)
        self.store.set_state("digest_last_date", today)
        if not incidents:
            return {"sent": False, "detail": "no active incidents"}
        counts = self.store.active_counts()
        lines = [
            f"Target: {self.config.target.name}",
            "Active incidents: " + ", ".join(
                f"{name}={count}" for name, count in counts.items() if count),
        ]
        for incident in incidents[:10]:
            lines.append(
                f"- [{incident['severity'].upper()}] {incident['title']} "
                f"(#{incident['id']}, {incident['agent']}, "
                f"{incident['occurrences']}x)")
        if len(incidents) > 10:
            lines.append(f"...and {len(incidents) - 10} more.")
        result = self.notifier.send(
            "[DIGEST] HAXNO Ops Desk", "\n".join(lines), "info",
            kind="digest", force=True)
        self.store.record_notification(
            incident_id=None, kind="digest", severity="info",
            channel=result.get("channel", self.notifier.channel),
            status=result.get("status", "unknown"),
            detail=result.get("detail", ""))
        return {"sent": result.get("status") in ("sent", "logged"),
                "status": result.get("status"), "count": len(incidents)}

    @staticmethod
    def _worse(current: str, candidate: str) -> str:
        return candidate if SEVERITY_ORDER.get(
            candidate, 0) > SEVERITY_ORDER.get(current, 0) else current

    @staticmethod
    def _run_status(severity: str) -> str:
        if severity == "critical":
            return "critical"
        if severity in ("high", "medium", "low"):
            return "warn"
        return "ok"


def result_status(results) -> str:
    """Worst agent status, used when a run has no master decisions."""
    statuses = [result.status for result in results]
    if "error" in statuses or "critical" in statuses:
        return "critical" if "critical" in statuses else "warn"
    if "warn" in statuses:
        return "warn"
    return "ok"


def incident_severity(results) -> str:
    return worst_severity(result.severity for result in results)
