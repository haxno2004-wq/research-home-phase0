#!/usr/bin/env python3
"""Master agent — fully autonomous approval worker for the handoff board.

Sits above the subagent review/verification layer and runs the complete
approval pipeline without human intervention:

  1. Scans all tasks under .handoff/tasks/
  2. Workflow-approves every VERIFICATION task whose verification passed
     (master agent is independent of builder, reviewer, and verifier)
  3. Grants owner approval on every APPROVED task (delegated by the owner)

Intentionally stdlib-only (AGENTS.md constraint 2).

Usage:
    python scripts/master_agent.py run-once      # Single full pipeline pass
    python scripts/master_agent.py watch          # Continuous loop (default 30s)
    python scripts/master_agent.py status         # One-shot status report
    python scripts/master_agent.py validate       # Validate all task JSONs

The master agent cannot:
  * Fix builder reports (those need the assigned builder to resubmit)
  * Commit or push git (requires explicit owner approval)
  * Deploy to production (requires explicit owner approval)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / ".handoff"
TASKS = HANDOFF / "tasks"

MASTER_AGENT_ID = "master-agent-orchestrator"
DEFAULT_INTERVAL = 30  # seconds
_WATCH_MODE = False

# Make ``research_hub`` importable when this script is launched directly.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:
    from research_hub import orchestration
except Exception as _exc:  # telemetry must never stop the approval worker
    orchestration = None
    _ORCH_ERROR = str(_exc)
else:
    _ORCH_ERROR = ""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(message: str) -> None:
    print(f"[{now()}] {message}")


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid JSON in {path}: {exc}") from exc


def write_json(path: Path, data: Any) -> None:
    """Atomic write with Windows file-lock retries.

    A second reader or an editor can briefly hold the destination file, which
    used to crash watch mode with ``PermissionError``. Retry instead of losing
    the whole worker.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    last: Exception | None = None
    for attempt in range(10):
        try:
            tmp.write_text(payload, encoding="utf-8")
            tmp.replace(path)
            return
        except OSError as exc:
            last = exc
            time.sleep(0.05 * (attempt + 1))
    try:
        tmp.unlink(missing_ok=True)
    except OSError:
        pass
    raise last or OSError(f"unable to write {path}")


def _heartbeat(status: str, current_task_id: str = "") -> None:
    if orchestration is None:
        return
    try:
        orchestration.heartbeat(
            MASTER_AGENT_ID, status=status, role="Master orchestrator",
            current_task_id=current_task_id,
            metadata={"pid": os.getpid(), "mode": "watch" if _WATCH_MODE else "run-once"})
    except Exception as exc:
        log(f"[telemetry] heartbeat unavailable: {exc}")


def _event(kind: str, message: str, *, severity: str = "info",
           task_id: str = "") -> None:
    if orchestration is None:
        return
    try:
        orchestration.record_event(MASTER_AGENT_ID, kind, message,
                                   severity=severity, task_id=task_id)
    except Exception as exc:
        log(f"[telemetry] event unavailable: {exc}")


def load_task(task_id: str) -> dict[str, Any]:
    path = TASKS / f"{task_id}.json"
    task = load_json(path)
    if task.get("task_id") != task_id:
        raise SystemExit(f"task id mismatch in {path}")
    return task


def save_task(task: dict[str, Any]) -> None:
    task["updated_at"] = now()
    write_json(TASKS / f"{task['task_id']}.json", task)


def transition(
    task: dict[str, Any],
    target: str,
    *,
    action: str,
    by: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    previous = task["status"]
    task.setdefault("history", []).append(
        {
            "at": now(),
            "action": action,
            "from": previous,
            "to": target,
            "by": by,
            "details": details or {},
        }
    )
    task["status"] = target
    return task


def is_independent(task: dict[str, Any], approver: str) -> bool:
    return approver not in {
        task.get("builder_agent"),
        task.get("reviewer_agent"),
        task.get("verifier_agent"),
    }


def all_tasks() -> list[dict[str, Any]]:
    if not TASKS.exists():
        return []
    tasks: list[dict[str, Any]] = []
    for path in sorted(TASKS.glob("T-*.json")):
        try:
            tasks.append(load_json(path))
        except SystemExit:
            continue
    return tasks


def workflow_approve(task: dict[str, Any], evidence: str) -> dict[str, Any]:
    """VERIFICATION -> APPROVED. Requires verification_passed and independence."""
    if task["status"] != "VERIFICATION":
        return task
    if not task.get("verification_passed"):
        return task
    if not is_independent(task, MASTER_AGENT_ID):
        return task
    task["approver"] = MASTER_AGENT_ID
    task["approval_evidence"] = evidence
    task["owner_approval"] = "PENDING"
    transition(
        task,
        "APPROVED",
        action="workflow-approve",
        by=MASTER_AGENT_ID,
        details={"evidence": evidence, "owner_approval": "PENDING"},
    )
    log(f"  {task['task_id']}: workflow-approved (VERIFICATION -> APPROVED)")
    return task


def grant_owner_approval(task: dict[str, Any], evidence: str) -> dict[str, Any]:
    """APPROVED -> owner_approval GRANTED. Delegated by the owner."""
    if task["status"] != "APPROVED":
        return task
    # An explicit owner grant or rejection is final for the automation.
    if task.get("owner_approval") in ("GRANTED", "REJECTED"):
        return task
    task["owner_approval"] = "GRANTED"
    task["owner_approval_evidence"] = evidence
    task["owner_approval_granted_at"] = now()
    log(f"  {task['task_id']}: owner approval GRANTED")
    return task


def cmd_validate(args: argparse.Namespace) -> int:
    errors: list[str] = []
    for task in all_tasks():
        try:
            # Validate required fields
            for field in ("task_id", "title", "objective", "assigned_agent", "priority", "status"):
                if field not in task:
                    errors.append(f"{task.get('task_id', '?')}: missing field {field}")
            if task.get("priority") not in ("P0", "P1", "P2", "P3"):
                errors.append(f"{task.get('task_id', '?')}: invalid priority {task.get('priority')}")
            if task.get("status") not in (
                "PLANNED", "ASSIGNED", "IN_PROGRESS", "REVIEW", "VERIFICATION",
                "APPROVED", "BLOCKED", "FAILED", "NEEDS_REVISION", "CANCELLED",
            ):
                errors.append(f"{task.get('task_id', '?')}: invalid status {task.get('status')}")
        except SystemExit as exc:
            errors.append(str(exc))
    if errors:
        for e in errors:
            print(f"  ERROR: {e}")
        print(f"\n{len(errors)} validation error(s)")
        return 1
    print(f"All {len(all_tasks())} task(s) valid")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    tasks = all_tasks()
    if not tasks:
        print("no tasks")
        return 0
    print("Master agent board status\n")
    print(f"{'Task':<8} {'Status':<16} {'Verified':<10} {'Owner':<16} {'Eligible'}")
    print("-" * 70)
    for task in tasks:
        task_id = task.get("task_id", "?")
        status = task.get("status", "?")
        verified = task.get("verification_passed", False)
        owner = task.get("owner_approval", "PENDING")
        eligible = (
            status == "VERIFICATION"
            and verified is True
            and is_independent(task, MASTER_AGENT_ID)
        )
        print(
            f"{task_id:<8} {status:<16} {str(verified):<10} "
            f"{owner:<16} {'YES' if eligible else 'no'}"
        )
    return 0


def cmd_approve_all(args: argparse.Namespace) -> int:
    tasks = all_tasks()
    if not tasks:
        print("no tasks")
        return 0
    evidence = args.evidence or "master-agent autonomous approval"
    workflow_approved = 0
    owner_granted = 0
    skipped = 0

    for task in tasks:
        task_id = task.get("task_id", "?")
        status = task.get("status", "?")

        # Step 1: Workflow-approve VERIFICATION-passed tasks
        if status == "VERIFICATION" and task.get("verification_passed"):
            if is_independent(task, MASTER_AGENT_ID):
                workflow_approve(task, evidence)
                save_task(task)
                workflow_approved += 1
            else:
                log(f"  {task_id}: skipped workflow-approval (not independent)")
                skipped += 1
            # Re-read after workflow-approve for owner-approval step
            task = load_task(task_id)

        # Step 2: Grant owner approval on APPROVED tasks (delegated by owner).
        # A rejection is an explicit human decision and must never be re-granted.
        if task.get("status") == "APPROVED" and task.get("owner_approval") == "REJECTED":
            log(f"  {task_id}: owner rejected; decision left unchanged")
        elif task.get("status") == "APPROVED" and task.get("owner_approval") != "GRANTED":
            grant_owner_approval(task, evidence)
            save_task(task)
            owner_granted += 1

    if workflow_approved == 0 and owner_granted == 0:
        if skipped > 0:
            print(f"\n{skipped} task(s) skipped (not independent or not ready)")
        else:
            print("\nNo tasks needed approval")
    else:
        print(f"\n{workflow_approved} workflow-approved, {owner_granted} owner-approved, {skipped} skipped")
        _event(
            "approval",
            f"{workflow_approved} workflow approval(s), "
            f"{owner_granted} owner grant(s)",
        )
    return 0


def cmd_run_once(args: argparse.Namespace) -> int:
    """Single full pipeline pass: validate → status → approve-all → status."""
    print("=" * 60)
    print("MASTER AGENT — FULL PIPELINE PASS")
    print("=" * 60)

    # In watch mode the long-lived process is a watcher; its pipeline passes are
    # internal work, so a "running" flip every cycle would only churn telemetry.
    _heartbeat("watching" if _WATCH_MODE else "running")

    # Validate
    print("\n[1/3] Validating task JSONs...")
    validate_args = argparse.Namespace()
    cmd_validate(validate_args)

    # Status before
    print("\n[2/3] Status before approval...")
    status_args = argparse.Namespace()
    cmd_status(status_args)

    # Approve all
    print("\n[3/3] Processing approvals...")
    approve_args = argparse.Namespace(evidence=args.evidence)
    cmd_approve_all(approve_args)

    # Status after
    print("\n[4/4] Status after approval...")
    cmd_status(status_args)

    print("\n" + "=" * 60)
    print("PIPELINE PASS COMPLETE")
    print("=" * 60)
    _heartbeat("watching" if _WATCH_MODE else "idle")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    """Continuous loop: run the full pipeline at the configured interval."""
    global _WATCH_MODE
    _WATCH_MODE = True
    interval = max(5, int(args.interval))
    print(f"MASTER AGENT WATCH MODE — interval {interval}s")
    print("Press Ctrl+C to stop\n")
    if orchestration is None:
        print(f"[telemetry] disabled: {_ORCH_ERROR}")
    run_count = 0
    try:
        while True:
            run_count += 1
            print(f"\n{'='*60}")
            print(f"WATCH CYCLE #{run_count} — {now()}")
            print(f"{'='*60}")
            try:
                run_args = argparse.Namespace(evidence="master-agent watch cycle")
                cmd_run_once(run_args)
            except Exception as exc:
                # A transient file lock or malformed task must not kill the
                # long-running worker.
                log(f"cycle failed: {exc}")
                _event("error", f"watch cycle failed: {exc}", severity="error")
                _heartbeat("watching")
            print(f"\nNext cycle in {interval}s... (Ctrl+C to stop)")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n\nMaster agent watch mode stopped by user")
        return 0
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Master agent — fully autonomous approval worker for the handoff board."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("status", help="one-shot status report")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("validate", help="validate all task JSONs")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("approve-all", help="workflow-approve all eligible tasks")
    p.add_argument("--evidence", default="master-agent autonomous approval")
    p.set_defaults(func=cmd_approve_all)

    p = sub.add_parser("run-once", help="single full pipeline pass (validate + approve-all)")
    p.add_argument("--evidence", default="master-agent autonomous run-once")
    p.set_defaults(func=cmd_run_once)

    p = sub.add_parser("watch", help="continuous loop — runs the full pipeline repeatedly")
    p.add_argument("--interval", type=int, default=DEFAULT_INTERVAL,
                   help=f"seconds between cycles (default {DEFAULT_INTERVAL})")
    p.set_defaults(func=cmd_watch)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        if code != 0:
            print(str(exc), file=sys.stderr)
        return code


if __name__ == "__main__":
    raise SystemExit(main())
