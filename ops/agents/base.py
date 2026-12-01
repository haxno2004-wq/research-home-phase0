"""Agent protocol shared by every Ops Desk sub-agent."""
from __future__ import annotations

from ops.models import AgentResult, Check


class Agent:
    name = "agent"

    def run(self, config) -> AgentResult:
        raise NotImplementedError


def check(key: str, title: str, status: str, severity: str = "info",
          detail: str = "", evidence: dict | None = None,
          remediation: str = "") -> Check:
    return Check(key=key, title=title, status=status, severity=severity,
                 detail=detail, evidence=evidence or {},
                 remediation=remediation)
