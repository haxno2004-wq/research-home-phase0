"""Shared value objects for the Ops Desk agents."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

SEVERITY_ORDER = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}
CHECK_STATUSES = {"ok", "warn", "fail", "skip"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def worst_severity(severities) -> str:
    best = "info"
    for severity in severities:
        if SEVERITY_ORDER.get(severity, 0) > SEVERITY_ORDER[best]:
            best = severity
    return best


def fingerprint(agent: str, check_key: str, target: str) -> str:
    raw = f"{agent}|{check_key}|{target}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


def sanitize(text: Any, *paths, limit: int = 600) -> str:
    """Make exception/detail text safe for logs: no newlines, no local paths.

    Typographic punctuation is folded to ASCII so a legacy Windows console,
    local JSONL log or webhook consumer can always render an alert.
    """
    value = " ".join(str(text).split())
    for path in paths:
        if path:
            value = value.replace(str(path), "<path>")
    for old, new in (("\u2014", "-"), ("\u2013", "-"), ("\u00b7", "|"),
                     ("\u2192", "->"), ("\u2026", "..."), ("\u00a0", " ")):
        value = value.replace(old, new)
    return value[:limit]


@dataclass
class Check:
    key: str
    title: str
    status: str
    severity: str = "info"
    detail: str = ""
    evidence: dict = field(default_factory=dict)
    remediation: str = ""

    def __post_init__(self):
        if self.status not in CHECK_STATUSES:
            raise ValueError(f"invalid check status: {self.status}")
        if self.severity not in SEVERITY_ORDER:
            raise ValueError(f"invalid severity: {self.severity}")
        if self.status in ("warn", "fail") and self.severity == "info":
            self.severity = "medium"

    @property
    def is_problem(self) -> bool:
        return self.status in ("warn", "fail")

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "title": self.title,
            "status": self.status,
            "severity": self.severity,
            "detail": self.detail,
            "evidence": self.evidence,
            "remediation": self.remediation,
        }


@dataclass
class AgentResult:
    agent: str
    started_at: str = field(default_factory=now_iso)
    finished_at: str = ""
    checks: list[Check] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def status(self) -> str:
        if self.error:
            return "error"
        severities = [c.severity for c in self.checks if c.is_problem]
        if not severities:
            return "ok"
        return "critical" if worst_severity(severities) == "critical" else "warn"

    @property
    def severity(self) -> str:
        return worst_severity(c.severity for c in self.checks if c.is_problem)

    def counts(self) -> dict:
        result = {"ok": 0, "warn": 0, "fail": 0, "skip": 0}
        for check in self.checks:
            result[check.status] = result.get(check.status, 0) + 1
        return result

    def to_dict(self) -> dict:
        return {
            "agent": self.agent,
            "status": self.status,
            "severity": self.severity,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "checks": [c.to_dict() for c in self.checks],
            "actions": self.actions,
            "error": self.error,
            "counts": self.counts(),
        }
