"""Scheduler and orchestration for the Ops Desk.

One process runs whichever agents are due, then hands every result to the
master.  A SQLite lease prevents two schedulers (or a scheduler and a manual
check) from overlapping.  The loop is deliberately boring: fixed cadences,
bounded timeouts, no code or data edits.
"""
from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone

from ops.agents import (DataGuardAgent, FlowAgent, SecurityAgent,
                        SentinelAgent)
from ops.config import OpsConfig
from ops.master import MasterAgent
from ops.models import AgentResult, now_iso, parse_iso, sanitize
from ops.notify import Notifier
from ops.report import write_report
from ops.store import OpsStore

AGENT_CLASSES = {
    "sentinel": SentinelAgent,
    "flow": FlowAgent,
    "security": SecurityAgent,
    "data_guard": DataGuardAgent,
}
AGENT_ORDER = ("sentinel", "flow", "security", "data_guard")


class Runner:
    def __init__(self, config: OpsConfig):
        self.config = config
        self.store = OpsStore(config.db_path)
        self.store.init()
        self.notifier = Notifier(config.notifications, config.log_path)

    def _log(self, message: str) -> None:
        self.config.log_path.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.config.log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{stamp} {message}\n")

    def _due(self, name: str, now: datetime) -> bool:
        state = self.store.get_agent_state(name)
        last = parse_iso(state.get("last_run_at", ""))
        if last is None:
            return True
        interval = self.config.agents[name].interval_seconds
        # If an agent errored, retry after a short backoff instead of waiting a
        # full security interval while monitoring is blind.
        if state.get("last_status") == "error":
            interval = min(interval, 120)
        return (now - last).total_seconds() >= interval

    def _selected(self, force: bool, only: list[str] | None,
                  now: datetime) -> list[str]:
        if only:
            return [name for name in only if name in AGENT_CLASSES]
        names = [name for name in AGENT_ORDER
                 if self.config.agents[name].enabled]
        if force:
            return names
        return [name for name in names if self._due(name, now)]

    def run_once(self, *, force: bool = False, only: list[str] | None = None,
                 trigger: str = "manual") -> dict:
        owner = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"
        if not self.store.acquire_lock(owner, ttl_seconds=900):
            return {"status": "locked", "detail": "another Ops Desk run is active"}
        run_id = None
        try:
            now = datetime.now(timezone.utc)
            selected = self._selected(force, only, now)
            if not selected:
                return {"status": "idle", "detail": "no agent is due"}
            run_id = self.store.start_run(trigger)
            results: list[AgentResult] = []
            for name in selected:
                started = now_iso()
                try:
                    result = AGENT_CLASSES[name]().run(self.config)
                except Exception as exc:  # noqa: BLE001 - isolation per agent
                    result = AgentResult(
                        agent=name, started_at=started, finished_at=now_iso(),
                        error=sanitize(exc, self.config.research_db,
                                       self.config.sentinel_db,
                                       self.config.backup_dir,
                                       self.config.app_log))
                if not result.finished_at:
                    result.finished_at = now_iso()
                result.agent = name
                results.append(result)
                self.store.record_agent_run(
                    run_id, name, result.status, len(result.checks),
                    result.error, result.actions)
                self.store.set_agent_state(name, result.status)
                self._log(
                    f"agent={name} status={result.status} "
                    f"checks={len(result.checks)} "
                    f"actions={len(result.actions)}"
                    + (f" error={result.error}" if result.error else ""))
                for action in result.actions:
                    self._log(f"sentinel_action={action}")

            master = MasterAgent(self.store, self.notifier, self.config)
            decisions = master.decide(results)
            status = decisions.get("status", "ok")
            check_count = sum(len(result.checks) for result in results)
            summary = (
                f"agents={len(results)} checks={check_count} "
                f"opened={decisions.get('opened', 0)} "
                f"updated={decisions.get('updated', 0)} "
                f"resolved={decisions.get('resolved', 0)} "
                f"notified={decisions.get('notified', 0)} "
                f"ai={decisions.get('ai_used', 0)}")
            self.store.finish_run(run_id, status, summary)
            try:
                report = write_report(self.store, self.config)
            except OSError as exc:
                report = {"error": sanitize(exc, self.config.report_dir)}
                self._log(f"report_error={report['error']}")
            self._log(f"run={run_id} status={status} {summary}")
            return {
                "status": status,
                "run_id": run_id,
                "agents": [result.to_dict() for result in results],
                "decisions": decisions,
                "report": report,
            }
        except Exception as exc:  # noqa: BLE001 - keep the loop alive
            if run_id is not None:
                try:
                    self.store.finish_run(run_id, "error", sanitize(exc))
                except Exception:
                    pass
            self._log(f"run_error={sanitize(exc)}")
            return {"status": "error", "run_id": run_id,
                    "detail": sanitize(exc)}
        finally:
            self.store.release_lock(owner)

    def loop(self, tick_seconds: int = 30) -> int:
        tick = max(10, min(int(tick_seconds), 300))
        self._log(f"loop_start tick={tick}s")
        try:
            while True:
                result = self.run_once(force=False, trigger="schedule")
                if result.get("status") not in ("idle", "locked"):
                    print(f"Ops Desk: {result.get('status')} "
                          f"run={result.get('run_id')}")
                time.sleep(tick)
        except KeyboardInterrupt:
            self._log("loop_stop keyboard")
            print("Ops Desk stopped.")
            return 0


def run_once(config: OpsConfig, force: bool = False,
             only: list[str] | None = None, trigger: str = "manual") -> dict:
    return Runner(config).run_once(force=force, only=only, trigger=trigger)
