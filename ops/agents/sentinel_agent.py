"""Sentinel sub-agent  -  the only agent allowed to perform self-heal actions.

It wraps the existing, deterministic ``research_hub.sentinel`` watchdog rather
than reimplementing restart limits or backup verification.  Its allow-listed
actions remain: verified backup, expired-session/cache purge, log rotation and
a bounded restart command supplied by the operator.
"""
from __future__ import annotations

from ops.agents.base import Agent, check
from ops.models import AgentResult, now_iso, sanitize

SEVERITY = {
    "service": "critical",
    "database": "critical",
    "backup": "high",
    "disk": "medium",
    "cleanup": "low",
    "logs": "low",
}
TITLES = {
    "service": "Service health",
    "database": "Database integrity",
    "backup": "Backup freshness",
    "disk": "Disk space",
    "cleanup": "Expired session/cache cleanup",
    "logs": "Application log rotation",
}
REMEDIATION = {
    "service": ("Check the service process and the configured restart command; "
                "the watchdog only retries within its threshold and daily cap."),
    "database": "Stop writes, inspect the SQLite file and restore the latest verified backup if needed.",
    "backup": "Confirm the backup directory is writable and the database exists.",
    "disk": "Free disk space or move old backups before the volume fills.",
    "cleanup": "Inspect the research database; expired-row cleanup failed.",
    "logs": "Check log file permissions and the configured rotation size.",
}


class SentinelAgent(Agent):
    name = "sentinel"

    def run(self, config) -> AgentResult:
        started = now_iso()
        try:
            from research_hub import sentinel
            result = sentinel.run_check(
                db_path=config.research_db,
                sentinel_db=config.sentinel_db,
                backup_dir=config.backup_dir,
                health_url=config.target.health_url,
                restart_cmd=(list(config.restart_cmd)
                             if config.allow_restart and config.restart_cmd
                             else None),
                min_free_mb=config.thresholds.disk_free_mb,
                backup_max_age_hours=config.thresholds.backup_max_age_hours,
                health_timeout=config.target.timeout_seconds,
                app_log=config.app_log,
            )
        except Exception as exc:  # noqa: BLE001 - one agent must not stop the desk
            return AgentResult(
                agent=self.name, started_at=started, finished_at=now_iso(),
                error=sanitize(exc, config.research_db, config.sentinel_db,
                               config.backup_dir, config.app_log))

        checks = []
        for item in result.get("checks", []):
            level = item.get("level", "ok")
            status = {"ok": "ok", "warn": "warn", "critical": "fail"}.get(
                level, "warn")
            name = item.get("check", "check")
            detail = item.get("message", "")
            action = item.get("action", "")
            if action:
                detail = f"{detail}  -  {action}"
            # A successful self-heal is logged as an action, not kept as an
            # open warning. The watchdog reports the stale state it found; the
            # desk records the remediation and stays quiet unless it failed.
            if (name == "backup" and level == "warn"
                    and action.startswith("created verified backup")):
                level = "ok"
                status = "ok"
            checks.append(check(
                key=f"sentinel.{name}",
                title=TITLES.get(name, name.replace("_", " ").title()),
                status=status,
                severity=SEVERITY.get(name, "medium") if level != "ok" else "info",
                detail=detail[:800],
                evidence={"check": name, "level": level},
                remediation=REMEDIATION.get(name, ""),
            ))
        return AgentResult(
            agent=self.name,
            started_at=started,
            finished_at=now_iso(),
            checks=checks,
            actions=[str(a)[:300] for a in result.get("actions", [])],
        )
