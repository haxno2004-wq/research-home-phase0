"""Orchestration telemetry and Command Center snapshots.

This module is the read/write boundary between the internal admin dashboard and
the real multi-agent runtime. It reads:

* ``.handoff/tasks/*.json``      — task contracts and lifecycle history
* ``.handoff/agents/**/*.md``    — builder, review and verification reports
* ``outputs/resarca/*.md``       — owner-facing mission deliverables
* ``ops_agents`` / ``ops_events`` / ``ops_checks`` — append-only runtime ledger

Nothing here invents activity. A value that was never recorded is returned as an
empty string or ``None`` so the dashboard can display ``Unavailable``.

Stdlib-only (AGENTS.md constraint 2).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from research_hub import db

ROOT = Path(__file__).resolve().parents[1]
HANDOFF_DIR = ROOT / ".handoff"
TASKS_DIR = HANDOFF_DIR / "tasks"
AGENTS_DIR = HANDOFF_DIR / "agents"
OUTPUTS_DIR = ROOT / "outputs" / "resarca"

MASTER_AGENT_ID = "master-agent-orchestrator"
TASK_ID_RE = re.compile(r"^[A-Z]{1,4}-\d{1,6}$")
TASK_IN_TEXT_RE = re.compile(r"\b([A-Z]{1,4}-\d{1,6})\b")

STATUS_ORDER = (
    "PLANNED", "ASSIGNED", "IN_PROGRESS", "REVIEW", "VERIFICATION",
    "APPROVED", "NEEDS_REVISION", "BLOCKED", "FAILED", "CANCELLED",
)
EXCEPTION_STATUSES = {"NEEDS_REVISION", "BLOCKED", "FAILED", "CANCELLED"}
OPEN_STATUSES = {"PLANNED", "ASSIGNED", "IN_PROGRESS", "REVIEW",
                 "VERIFICATION", "NEEDS_REVISION", "BLOCKED"}

ROLE_LABELS = {
    "orchestrator": "Orchestrator",
    MASTER_AGENT_ID: "Master orchestrator",
    "research-orchestrator": "Research orchestrator",
    "product-architect": "Product architect",
    "ui-ux-designer": "UI/UX designer",
    "frontend-engineer": "Frontend engineer",
    "backend-engineer": "Backend engineer",
    "database-engineer": "Database engineer",
    "research-data-specialist": "Research data specialist",
    "qa-accessibility": "QA & accessibility",
    "security-reviewer": "Security reviewer",
    "code-reviewer": "Code reviewer",
    "devops-engineer": "DevOps engineer",
    "documentation-specialist": "Documentation specialist",
    "freebuff-external": "External reviewer (Freebuff)",
}

ACTIVE_AGENT_STATUSES = {"working", "reviewing", "verifying", "watching",
                         "running", "online"}

_LAST_KNOWN: dict[str, Any] = {}
_GIT_CACHE: dict[str, Any] = {"at": 0.0, "data": None}


# ---------------------------------------------------------------------------
# time / json helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _epoch(value: Any) -> float:
    parsed = parse_dt(value)
    return parsed.timestamp() if parsed else 0.0


def _iso_from_epoch(value: float) -> str:
    return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> Any:
    """Read a JSON file that another process may be replacing atomically."""
    last: Exception | None = None
    for attempt in range(4):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            last = exc
            time.sleep(0.03 * (attempt + 1))
    raise last or OSError(f"unable to read {path}")


def _atomic_write_json(path: Path, data: Any) -> None:
    """Write JSON atomically with Windows file-lock retries."""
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


def _rel(value: Any) -> str:
    """Relative path without leaking an absolute local path."""
    if not value:
        return ""
    try:
        return Path(str(value)).resolve().relative_to(ROOT).as_posix()
    except (OSError, ValueError):
        return Path(str(value)).name


def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------
# ops ledger
# ---------------------------------------------------------------------------

def _write(sql: str, params: tuple = ()) -> None:
    con = db.connect()
    try:
        with con:
            con.execute(sql, params)
    except sqlite3.OperationalError:
        # The app may not have opened the new schema yet (for example a master
        # agent started before the upgrade). Initialise once and retry.
        con.close()
        db.init_db()
        con = db.connect()
        try:
            with con:
                con.execute(sql, params)
        finally:
            con.close()
        return
    finally:
        try:
            con.close()
        except sqlite3.Error:
            pass


def _query(sql: str, params: tuple = ()) -> list[dict]:
    try:
        con = db.connect()
    except sqlite3.Error:
        return []
    try:
        con.row_factory = sqlite3.Row
        return [dict(row) for row in con.execute(sql, params).fetchall()]
    except sqlite3.Error:
        return []
    finally:
        con.close()


def record_event(actor: str, kind: str, message: str, *, task_id: str = "",
                 severity: str = "info", detail: dict | None = None) -> None:
    """Append one real orchestrator event. Callers decide when an event exists."""
    safe_severity = severity if severity in ("info", "warn", "error") else "info"
    _write(
        "INSERT INTO ops_events(at,actor,kind,severity,task_id,message,detail) "
        "VALUES(?,?,?,?,?,?,?)",
        (now_iso(), actor[:120], kind[:60], safe_severity, task_id[:40],
         message[:500], json.dumps(detail or {}, ensure_ascii=False)[:4000]),
    )


def heartbeat(agent_id: str, *, status: str = "online", role: str = "",
              current_task_id: str = "", session_id: str = "",
              metadata: dict | None = None) -> None:
    """Upsert a real process heartbeat and log only transitions."""
    if not agent_id:
        return
    role = role or ROLE_LABELS.get(agent_id, "Specialist agent")
    stamp = now_iso()
    existing = _query(
        "SELECT status,current_task_id,metadata FROM ops_agents WHERE agent_id = ?",
        (agent_id,))
    previous = existing[0] if existing else None
    # Omitting metadata keeps the last observed payload instead of erasing it.
    payload = (json.dumps(metadata, ensure_ascii=False)[:4000] if metadata is not None
               else (previous or {}).get("metadata") or "{}")
    _write(
        "INSERT INTO ops_agents(agent_id,role,status,current_task_id,session_id,"
        "heartbeat_at,last_seen_at,metadata,created_at,updated_at) "
        "VALUES(?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(agent_id) DO UPDATE SET role=excluded.role, "
        "status=excluded.status, current_task_id=excluded.current_task_id, "
        "session_id=excluded.session_id, heartbeat_at=excluded.heartbeat_at, "
        "last_seen_at=excluded.last_seen_at, metadata=excluded.metadata, "
        "updated_at=excluded.updated_at",
        (agent_id[:120], role[:120], status[:40], current_task_id[:40],
         session_id[:120], stamp, stamp, payload, stamp, stamp),
    )
    changed = (not previous or previous.get("status") != status
               or previous.get("current_task_id") != current_task_id)
    if changed:
        record_event(agent_id, "heartbeat",
                     f"{role} is {status}"
                     + (f" on {current_task_id}" if current_task_id else ""),
                     task_id=current_task_id, detail={"status": status})


def record_check(name: str, status: str, summary: str, *, duration_ms: int = 0,
                 command: str = "", output: str = "", actor: str = "system",
                 commit_sha: str = "") -> None:
    """Persist a real validation/test result. Never synthesise a pass."""
    safe_status = status if status in ("pass", "fail", "error", "unavailable") else "error"
    _write(
        "INSERT INTO ops_checks(at,name,status,summary,duration_ms,command,"
        "output,commit_sha,actor) VALUES(?,?,?,?,?,?,?,?,?)",
        (now_iso(), name[:80], safe_status, summary[:500], int(duration_ms),
         command[:300], output[:20000], commit_sha[:40], actor[:120]),
    )
    record_event(actor, "check", f"{name}: {safe_status} — {summary}",
                 severity="info" if safe_status == "pass" else "error",
                 detail={"check": name, "status": safe_status})


def latest_check(name: str) -> dict | None:
    rows = _query("SELECT * FROM ops_checks WHERE name = ? ORDER BY id DESC LIMIT 1",
                  (name,))
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# task registry
# ---------------------------------------------------------------------------

def load_tasks() -> tuple[list[dict], list[dict]]:
    tasks: list[dict] = []
    errors: list[dict] = []
    if not TASKS_DIR.exists():
        return tasks, errors
    for path in sorted(TASKS_DIR.glob("T-*.json")):
        try:
            data = _read_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append({"file": path.name, "error": str(exc)[:300]})
            continue
        if not isinstance(data, dict):
            errors.append({"file": path.name, "error": "task JSON is not an object"})
            continue
        if data.get("task_id") != path.stem:
            errors.append({"file": path.name, "error": "task_id does not match filename"})
            continue
        tasks.append(data)
    tasks.sort(key=lambda item: (str(item.get("task_id", "")),
                                 -_epoch(item.get("updated_at"))))
    return tasks, errors


def task_view(task: dict) -> dict:
    """Admin-safe task projection: no secrets, no absolute paths."""
    history = list(task.get("history") or [])
    return {
        "task_id": task.get("task_id", ""),
        "title": task.get("title", ""),
        "objective": task.get("objective", ""),
        "status": task.get("status", "PLANNED"),
        "priority": task.get("priority", ""),
        "assigned_agent": task.get("assigned_agent", ""),
        "dependencies": list(task.get("dependencies") or []),
        "owner_approval": task.get("owner_approval", "PENDING"),
        "owner_approval_granted_at": task.get("owner_approval_granted_at", ""),
        "verification_passed": bool(task.get("verification_passed")),
        "builder_agent": task.get("builder_agent", ""),
        "reviewer_agent": task.get("reviewer_agent", ""),
        "verifier_agent": task.get("verifier_agent", ""),
        "approver": task.get("approver", ""),
        "approval_evidence": _rel(task.get("approval_evidence", "")),
        "builder_report": _rel(task.get("builder_report", "")),
        "review_report": _rel(task.get("review_report", "")),
        "verification_report": _rel(task.get("verification_report", "")),
        "acceptance_criteria": list(task.get("acceptance_criteria") or []),
        "test_requirements": list(task.get("test_requirements") or []),
        "created_at": task.get("created_at", ""),
        "updated_at": task.get("updated_at", ""),
        "history_count": len(history),
        "history": history[-30:],
    }


def _task_events(tasks: list[dict]) -> list[dict]:
    kind_map = {
        "create": "planning",
        "assign": "routing",
        "record-session": "routing",
        "start": "execution",
        "submit-review": "handoff",
        "record-review": "review",
        "resubmit": "handoff",
        "record-verification": "verification",
        "verification-pass": "verification",
        "workflow-approve": "approval",
        "owner-approval-grant": "owner-approval",
        "owner-approval-reject": "owner-approval",
        "approve": "approval",
        "block": "exception",
        "fail": "exception",
        "retry": "recovery",
        "cancel": "exception",
    }
    items: list[dict] = []
    for task in tasks:
        task_id = task.get("task_id", "")
        title = task.get("title", "")
        for entry in task.get("history") or []:
            action = str(entry.get("action", "event"))
            target = entry.get("to") or ""
            message = action.replace("-", " ")
            if entry.get("from") and target:
                message += f" · {entry.get('from')} → {target}"
            elif target:
                message += f" → {target}"
            items.append({
                "at": entry.get("at", ""),
                "actor": entry.get("by", "system"),
                "kind": kind_map.get(action, "status"),
                "action": action,
                "severity": "warn" if action in ("block", "fail", "cancel") else "info",
                "task_id": task_id,
                "task_title": title,
                "message": message,
                "detail": entry.get("details") or {},
            })
    return items


def _ops_events(limit: int = 300) -> list[dict]:
    rows = _query("SELECT * FROM ops_events ORDER BY id DESC LIMIT ?", (limit,))
    items = []
    for row in rows:
        detail: Any = row.get("detail") or "{}"
        try:
            parsed = json.loads(detail) if isinstance(detail, str) else detail
        except (TypeError, json.JSONDecodeError):
            parsed = {}
        items.append({
            "at": row.get("at", ""),
            "actor": row.get("actor", "system"),
            "kind": row.get("kind", "event"),
            "action": row.get("kind", "event"),
            "severity": row.get("severity", "info"),
            "task_id": row.get("task_id", ""),
            "task_title": "",
            "message": row.get("message", ""),
            "detail": parsed,
        })
    return items


def activity_feed(tasks: list[dict], limit: int = 150) -> list[dict]:
    items = _task_events(tasks) + _ops_events(limit * 2)
    items.sort(key=lambda item: _epoch(item.get("at")), reverse=True)
    seen: set[tuple] = set()
    result: list[dict] = []
    last_kind_by_actor: dict[str, str] = {}
    for item in items:
        key = (item.get("task_id", ""), item.get("actor", ""),
               item.get("kind", ""), item.get("action", ""),
               str(item.get("at", ""))[:16], str(item.get("message", ""))[:120])
        if key in seen:
            continue
        seen.add(key)
        actor = item.get("actor", "")
        kind = item.get("kind", "")
        # Routine watch-cycle heartbeats repeat forever. The newest one per
        # actor is kept; later consecutive heartbeats from that actor are not.
        if kind == "heartbeat" and last_kind_by_actor.get(actor) == "heartbeat":
            continue
        last_kind_by_actor[actor] = kind
        result.append(item)
        if len(result) >= limit:
            break
    return result


# ---------------------------------------------------------------------------
# agents
# ---------------------------------------------------------------------------

def _ops_agents() -> dict[str, dict]:
    return {row["agent_id"]: row for row in _query("SELECT * FROM ops_agents")}


def _agent_current_task(agent_id: str, tasks: list[dict]) -> dict | None:
    candidates: list[dict] = []
    for task in tasks:
        status = task.get("status")
        if status in ("ASSIGNED", "IN_PROGRESS", "NEEDS_REVISION") \
                and task.get("assigned_agent") == agent_id:
            candidates.append(task)
        elif status == "REVIEW" and task.get("reviewer_agent") == agent_id:
            candidates.append(task)
        elif status == "VERIFICATION" and task.get("verifier_agent") == agent_id:
            candidates.append(task)
    if not candidates:
        return None
    return max(candidates, key=lambda item: _epoch(item.get("updated_at")))


def agents_view(tasks: list[dict]) -> list[dict]:
    runtime = _ops_agents()
    known: set[str] = set()
    for task in tasks:
        for key in ("assigned_agent", "builder_agent", "reviewer_agent",
                    "verifier_agent", "approver"):
            value = str(task.get(key) or "").strip()
            if value:
                known.add(value)
        for entry in task.get("history") or []:
            value = str(entry.get("by") or "").strip()
            if value:
                known.add(value)
    known.update(runtime.keys())

    agents: list[dict] = []
    for agent_id in known:
        current = _agent_current_task(agent_id, tasks)
        hb = runtime.get(agent_id)
        hb_at = (hb or {}).get("heartbeat_at", "")
        hb_age = time.time() - _epoch(hb_at) if hb_at else None
        last_observed = ""
        history: list[dict] = []
        for task in tasks:
            for entry in task.get("history") or []:
                if entry.get("by") != agent_id:
                    continue
                item = {
                    "at": entry.get("at", ""),
                    "action": entry.get("action", ""),
                    "task_id": task.get("task_id", ""),
                    "from": entry.get("from") or "",
                    "to": entry.get("to") or "",
                }
                history.append(item)
                if _epoch(item["at"]) > _epoch(last_observed):
                    last_observed = item["at"]
        history.sort(key=lambda item: _epoch(item.get("at")), reverse=True)

        if hb and hb_age is not None and hb_age <= 90:
            status = str(hb.get("status") or "online")
            source = "heartbeat"
        elif hb and hb_age is not None and hb_age <= 600:
            status = "stale"
            source = "heartbeat"
        elif current and current.get("status") == "REVIEW":
            status = "reviewing"
            source = "task-state"
        elif current and current.get("status") == "VERIFICATION":
            status = "verifying"
            source = "task-state"
        elif current:
            status = "working"
            source = "task-state"
        elif last_observed and time.time() - _epoch(last_observed) <= 86400:
            status = "idle"
            source = "task-history"
        elif last_observed:
            status = "inactive"
            source = "task-history"
        else:
            status = "unknown"
            source = "unavailable"

        agents.append({
            "agent_id": agent_id,
            "role": (hb or {}).get("role") or ROLE_LABELS.get(agent_id, "Specialist agent"),
            "status": status,
            "status_source": source,
            "current_task_id": (current or {}).get("task_id", ""),
            "current_task_title": (current or {}).get("title", ""),
            "current_task_status": (current or {}).get("status", ""),
            "heartbeat_at": hb_at,
            "heartbeat_age_seconds": int(hb_age) if hb_age is not None else None,
            "last_observed_at": last_observed,
            "task_count": sum(1 for task in tasks
                              if task.get("assigned_agent") == agent_id),
            "history_count": len(history),
            "history": history[:10],
            "session_id": (hb or {}).get("session_id", ""),
            "metadata": (hb or {}).get("metadata", "{}"),
        })

    status_rank = {"working": 0, "reviewing": 0, "verifying": 0, "watching": 0,
                   "running": 0, "online": 0, "stale": 2, "idle": 3,
                   "inactive": 4, "unknown": 5}
    agents.sort(key=lambda item: (
        0 if item["agent_id"] == MASTER_AGENT_ID else 1,
        status_rank.get(item["status"], 5),
        item["agent_id"],
    ))
    return agents


def _agent_summary(agents: list[dict]) -> dict:
    active = [a for a in agents if a["status"] in ACTIVE_AGENT_STATUSES]
    heartbeat_count = sum(1 for a in agents if a["heartbeat_at"])
    return {
        "total": len(agents),
        "active": len(active),
        "with_heartbeat": heartbeat_count,
        "without_heartbeat": len(agents) - heartbeat_count,
        "by_status": dict(Counter(a["status"] for a in agents)),
        "source": "task registry + ops_agents heartbeats",
    }


# ---------------------------------------------------------------------------
# deliverables
# ---------------------------------------------------------------------------

def _review_status(task: dict | None) -> str:
    if not task:
        return "unlinked"
    status = task.get("status", "")
    if status == "APPROVED" and task.get("owner_approval") == "GRANTED":
        return "approved"
    if status == "APPROVED":
        return "workflow-approved"
    if status in ("REVIEW", "VERIFICATION"):
        return "in-review"
    if status == "NEEDS_REVISION":
        return "needs-revision"
    if status == "FAILED":
        return "failed"
    if status == "BLOCKED":
        return "blocked"
    return status.lower() or "linked"


def _deliverable_rows(tasks: list[dict]) -> list[dict]:
    by_id = {task.get("task_id"): task for task in tasks}
    rows: list[dict] = []
    candidates: list[tuple[Path, str]] = []
    if AGENTS_DIR.exists():
        candidates.extend((path, "agent-report")
                          for path in AGENTS_DIR.rglob("*.md"))
    if OUTPUTS_DIR.exists():
        candidates.extend((path, "mission-deliverable")
                          for path in OUTPUTS_DIR.glob("*.md"))
    for path, area in candidates:
        try:
            stat = path.stat()
        except OSError:
            continue
        match = TASK_IN_TEXT_RE.search(path.name) or TASK_IN_TEXT_RE.search(
            path.parent.name)
        task_id = match.group(1) if match else ""
        task = by_id.get(task_id)
        rows.append({
            "name": path.name,
            "path": _rel(path),
            "area": area,
            "task_id": task_id,
            "task_title": (task or {}).get("title", ""),
            "review_status": _review_status(task),
            "size": stat.st_size,
            "modified_at": _iso_from_epoch(stat.st_mtime),
        })
    rows.sort(key=lambda item: item["modified_at"], reverse=True)
    return rows[:500]


def git_view() -> dict:
    """Recent code changes. Cached briefly so SSE snapshots stay cheap."""
    if _GIT_CACHE["data"] is not None and time.time() - _GIT_CACHE["at"] < 30:
        return _GIT_CACHE["data"]
    result: dict[str, Any] = {"available": False, "branch": "", "head": "",
                              "commits": []}
    try:
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT,
            capture_output=True, text=True, timeout=5, shell=False)
        head = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
            capture_output=True, text=True, timeout=5, shell=False)
        log = subprocess.run(
            ["git", "log", "-10", "--date=iso-strict",
             "--pretty=format:%h%x1f%ad%x1f%s%x1e"],
            cwd=ROOT, capture_output=True, text=True, timeout=8, shell=False)
        commits = []
        for chunk in log.stdout.split("\x1e"):
            chunk = chunk.strip()
            if not chunk:
                continue
            parts = chunk.split("\x1f")
            if len(parts) >= 3:
                commits.append({"sha": parts[0], "at": parts[1],
                                "subject": parts[2]})
        result = {
            "available": branch.returncode == 0 and head.returncode == 0,
            "branch": branch.stdout.strip() if branch.returncode == 0 else "",
            "head": head.stdout.strip() if head.returncode == 0 else "",
            "commits": commits,
        }
    except (OSError, subprocess.SubprocessError):
        pass
    _GIT_CACHE["data"] = result
    _GIT_CACHE["at"] = time.time()
    return result


# ---------------------------------------------------------------------------
# workflow / approvals / checks
# ---------------------------------------------------------------------------

def workflow_view(tasks: list[dict], agents: list[dict]) -> dict:
    counts = Counter(task.get("status", "") for task in tasks)
    runtime = _ops_agents()
    master = runtime.get(MASTER_AGENT_ID, {})
    master_hb = master.get("heartbeat_at", "")
    master_age = time.time() - _epoch(master_hb) if master_hb else None
    master_online = master_age is not None and master_age <= 90
    last_by_status: dict[str, list[dict]] = {}
    for task in tasks:
        last_by_status.setdefault(task.get("status", ""), []).append(task)

    def stage_tasks(statuses: set[str], limit: int = 6) -> list[dict]:
        selected = [task for task in tasks if task.get("status") in statuses]
        selected.sort(key=lambda item: _epoch(item.get("updated_at")), reverse=True)
        return [{"task_id": task.get("task_id", ""),
                 "title": task.get("title", ""),
                 "status": task.get("status", "")}
                for task in selected[:limit]]

    stages = [
        {
            "id": "master",
            "label": "Master Agent",
            "description": "Approval worker, heartbeats and owner grants",
            "count": 1 if master_online else 0,
            "metric": "orchestrator online",
            "status": ("watching" if master_online and master.get("status") == "watching"
                       else "stale" if master_hb
                       else "unavailable"),
            "last_at": master_hb,
            "tasks": [],
        },
        {
            "id": "router",
            "label": "Task Router",
            "description": "Task contracts created and assigned to a specialist",
            "count": counts.get("PLANNED", 0) + counts.get("ASSIGNED", 0),
            "metric": "queued tasks",
            "status": "ready",
            "last_at": _task_time(tasks, "assign"),
            "tasks": stage_tasks({"PLANNED", "ASSIGNED"}),
        },
        {
            "id": "specialists",
            "label": "Specialist Agents",
            "description": "Builders actively executing their task contracts",
            "count": counts.get("IN_PROGRESS", 0),
            "metric": "in progress",
            "status": "working" if counts.get("IN_PROGRESS", 0) else "idle",
            "last_at": _task_time(tasks, "start"),
            "tasks": stage_tasks({"IN_PROGRESS", "NEEDS_REVISION"}),
        },
        {
            "id": "review",
            "label": "Review",
            "description": "Independent reviewer checks the builder report",
            "count": counts.get("REVIEW", 0),
            "metric": "in review",
            "status": "reviewing" if counts.get("REVIEW", 0) else "idle",
            "last_at": _task_time(tasks, "submit-review"),
            "tasks": stage_tasks({"REVIEW"}),
        },
        {
            "id": "integration",
            "label": "Integration",
            "description": "Workflow-approved changes integrated by the orchestrator",
            "count": counts.get("APPROVED", 0),
            "metric": "approved",
            "status": "complete" if counts.get("APPROVED", 0) else "idle",
            "last_at": _task_time(tasks, "workflow-approve"),
            "tasks": stage_tasks({"APPROVED"}),
        },
        {
            "id": "qa",
            "label": "QA & Verification",
            "description": "Independent verification evidence before approval",
            "count": counts.get("VERIFICATION", 0),
            "metric": "awaiting verification",
            "status": "verifying" if counts.get("VERIFICATION", 0) else "idle",
            "last_at": _task_time(tasks, "verification-pass"),
            "tasks": stage_tasks({"VERIFICATION"}),
        },
    ]
    return {
        "stages": stages,
        "counts": dict(counts),
        "order": list(STATUS_ORDER),
        "exceptions": counts.get("BLOCKED", 0) + counts.get("FAILED", 0)
                      + counts.get("NEEDS_REVISION", 0),
        "master_agent": {
            "agent_id": MASTER_AGENT_ID,
            "status": master.get("status", "unavailable"),
            "heartbeat_at": master_hb,
            "current_task_id": master.get("current_task_id", ""),
        },
        "assignment": [
            {"agent_id": agent["agent_id"], "role": agent["role"],
             "status": agent["status"],
             "task_id": agent["current_task_id"],
             "task_title": agent["current_task_title"]}
            for agent in agents[:30]
        ],
    }


def _task_time(tasks: list[dict], action: str) -> str:
    latest = ""
    for task in tasks:
        for entry in task.get("history") or []:
            if entry.get("action") == action and _epoch(entry.get("at")) > _epoch(latest):
                latest = entry.get("at", "")
    return latest


def approvals_view(tasks: list[dict]) -> dict:
    pending = []
    history = []
    for task in tasks:
        status = task.get("status", "")
        owner = task.get("owner_approval", "PENDING")
        # Only an explicit PENDING decision needs the owner; a REJECTED task
        # stays rejected until a human changes it.
        if status == "APPROVED" and owner == "PENDING":
            pending.append({
                "task_id": task.get("task_id", ""),
                "title": task.get("title", ""),
                "priority": task.get("priority", ""),
                "owner_approval": owner,
                "updated_at": task.get("updated_at", ""),
                "approval_evidence": _rel(task.get("approval_evidence", "")),
                "builder_agent": task.get("builder_agent", ""),
            })
        for entry in task.get("history") or []:
            action = entry.get("action", "")
            if action.startswith("owner-approval") or action == "workflow-approve":
                decision = ("granted" if action == "owner-approval-grant"
                            else "rejected" if action == "owner-approval-reject"
                            else "workflow-approved")
                details = entry.get("details") or {}
                history.append({
                    "task_id": task.get("task_id", ""),
                    "title": task.get("title", ""),
                    "decision": decision,
                    "actor": entry.get("by", ""),
                    "at": entry.get("at", ""),
                    "note": str(details.get("note", ""))[:500],
                })
    history.sort(key=lambda item: _epoch(item.get("at")), reverse=True)
    return {
        "pending": pending,
        "history": history[:50],
        "granted": sum(1 for task in tasks
                       if task.get("owner_approval") == "GRANTED"),
        "rejected": sum(1 for task in tasks
                        if task.get("owner_approval") == "REJECTED"),
        "pending_count": len(pending),
    }


def _checks_view() -> dict:
    rows = _query("SELECT * FROM ops_checks ORDER BY id DESC LIMIT 20")
    latest: dict[str, dict] = {}
    for row in rows:
        latest.setdefault(row.get("name", ""), row)
    for row in rows:
        row.pop("output", None)
    return {
        "checks": rows,
        "latest_by_name": latest,
        "available": bool(rows),
        "source": "ops_checks ledger (real executed commands only)",
    }


# ---------------------------------------------------------------------------
# overview / settings
# ---------------------------------------------------------------------------

def _health(tasks: list[dict], agents: list[dict], approvals: dict) -> dict:
    if not tasks:
        return {"score": 0, "label": "No data", "basis": [
            "No task contracts are present under .handoff/tasks."]}
    counts = Counter(task.get("status", "") for task in tasks)
    deductions: list[str] = []
    score = 100
    for status, penalty, label in (
        ("FAILED", 20, "failed task"),
        ("BLOCKED", 15, "blocked task"),
        ("NEEDS_REVISION", 10, "task in revision"),
    ):
        count = counts.get(status, 0)
        if count:
            score -= penalty * count
            deductions.append(f"{count} {label}{'s' if count != 1 else ''}")
    stale = 0
    now = time.time()
    for task in tasks:
        if task.get("status") in ("IN_PROGRESS", "REVIEW", "VERIFICATION") \
                and now - _epoch(task.get("updated_at")) > 86400:
            stale += 1
    if stale:
        score -= 5 * stale
        deductions.append(f"{stale} active task(s) unchanged for over 24h")
    if approvals.get("pending_count"):
        score -= 2 * approvals["pending_count"]
        deductions.append(f"{approvals['pending_count']} owner decision(s) pending")
    offline = sum(1 for agent in agents if agent["status"] in ("stale", "offline"))
    if offline:
        score -= 2 * offline
        deductions.append(f"{offline} agent runtime(s) stale or offline")
    score = max(0, min(100, score))
    if score >= 90:
        label = "Healthy"
    elif score >= 70:
        label = "Attention"
    elif score > 0:
        label = "At risk"
    else:
        label = "Critical"
    return {
        "score": score,
        "label": label,
        "basis": deductions or ["No blocking task, approval or runtime signals."],
        "derived_from": "task registry, owner approvals and runtime heartbeats",
    }


def _db_settings() -> dict:
    path = Path(db.DB_PATH)
    info = {
        "file": path.name,
        "exists": path.exists(),
        "size_bytes": 0,
        "tables": 0,
        "journal_mode": "",
        "ops_rows": {},
        "reachable": False,
        "error": "",
    }
    try:
        info["size_bytes"] = path.stat().st_size if path.exists() else 0
        con = db.connect()
        try:
            info["reachable"] = True
            info["journal_mode"] = str(
                con.execute("PRAGMA journal_mode").fetchone()[0])
            info["tables"] = int(con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'"
            ).fetchone()[0])
            for table in ("ops_agents", "ops_events", "ops_checks"):
                try:
                    info["ops_rows"][table] = int(con.execute(
                        f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                except sqlite3.Error:
                    info["ops_rows"][table] = 0
        finally:
            con.close()
    except (OSError, sqlite3.Error) as exc:
        info["error"] = str(exc)[:300]
    return info


def settings_view(*, app_version: str, started_at: float) -> dict:
    runtime = _ops_agents()
    master = runtime.get(MASTER_AGENT_ID, {})
    db_info = _db_settings()
    flags = {
        "payment_mode": os.environ.get("RH_PAYMENT_MODE", "sandbox").strip() or "sandbox",
        "paid_mode": _truthy(os.environ.get("RH_PAID_MODE")),
        "trust_proxy": _truthy(os.environ.get("RH_TRUST_PROXY")),
        "razorpay_configured": bool(os.environ.get("RH_RAZORPAY_KEY_ID")
                                    and os.environ.get("RH_RAZORPAY_KEY_SECRET")),
        "cashfree_configured": bool(os.environ.get("RH_CASHFREE_APP_ID")
                                    and os.environ.get("RH_CASHFREE_SECRET_KEY")),
        "openalex_configured": bool(os.environ.get("RH_OPENALEX_API_KEY")
                                    or os.environ.get("OPENALEX_API_KEY")),
    }
    return {
        "backend": {
            "status": "online",
            "version": app_version,
            "python": platform.python_version(),
            "platform": platform.system() or "Unavailable",
            "started_at": _iso_from_epoch(started_at) if started_at else "",
            "uptime_seconds": int(time.time() - started_at) if started_at else 0,
        },
        "database": db_info,
        "orchestrator": {
            "task_directory": _rel(TASKS_DIR),
            "task_directory_exists": TASKS_DIR.exists(),
            "task_files": len(list(TASKS_DIR.glob("T-*.json")))
            if TASKS_DIR.exists() else 0,
            "master_status": master.get("status", "unavailable"),
            "master_heartbeat_at": master.get("heartbeat_at", ""),
            "master_current_task": master.get("current_task_id", ""),
            "watch_interval_seconds": 30,
        },
        "connection": {
            "mode": "server-sent events + polling fallback",
            "sse_endpoint": "/api/admin/command-center/stream",
            "poll_seconds": 5,
            "snapshot_endpoint": "/api/admin/command-center/snapshot",
        },
        "flags": flags,
        "security": {
            "admin_only": True,
            "csrf_on_actions": True,
            "audit_logging": True,
            "secret_values_exposed": False,
            "command_execution": "allowlisted handoff validation only",
        },
    }


def overview_view(tasks: list[dict], agents: list[dict], approvals: dict,
                  activity: list[dict]) -> dict:
    counts = Counter(task.get("status", "") for task in tasks)
    priorities = Counter(task.get("priority", "") for task in tasks)
    total = len(tasks)
    approved = counts.get("APPROVED", 0)
    return {
        "agents": _agent_summary(agents),
        "tasks": {
            "total": total,
            "approved": approved,
            "owner_granted": approvals.get("granted", 0),
            "active": counts.get("IN_PROGRESS", 0) + counts.get("REVIEW", 0)
                      + counts.get("VERIFICATION", 0),
            "pending_owner": approvals.get("pending_count", 0),
            "exceptions": counts.get("NEEDS_REVISION", 0) + counts.get("BLOCKED", 0)
                          + counts.get("FAILED", 0),
            "by_status": dict(counts),
            "by_priority": dict(priorities),
            "completion_pct": round(approved / total * 100) if total else 0,
        },
        "health": _health(tasks, agents, approvals),
        "recent_activity": activity[:10],
        "attention": [
            {
                "task_id": task.get("task_id", ""),
                "title": task.get("title", ""),
                "status": task.get("status", ""),
                "priority": task.get("priority", ""),
                "updated_at": task.get("updated_at", ""),
            }
            for task in tasks
            if task.get("status") in ("FAILED", "BLOCKED", "NEEDS_REVISION")
        ][:8],
    }


# ---------------------------------------------------------------------------
# snapshot
# ---------------------------------------------------------------------------

def snapshot(*, app_version: str = "", started_at: float = 0.0,
             activity_limit: int = 150, viewer: dict | None = None) -> dict:
    tasks, errors = load_tasks()
    views = [task_view(task) for task in tasks]
    agents = agents_view(tasks)
    approvals = approvals_view(tasks)
    activity = activity_feed(tasks, limit=max(20, min(int(activity_limit), 300)))
    deliverables = _deliverable_rows(tasks)
    checks = _checks_view()
    workflow = workflow_view(tasks, agents)
    overview = overview_view(tasks, agents, approvals, activity)
    settings = settings_view(app_version=app_version, started_at=started_at)
    return {
        "meta": {
            "generated_at": now_iso(),
            "source_available": TASKS_DIR.exists(),
            "source": "handoff task registry + ops ledger + filesystem",
            "task_errors": errors,
            "viewer": {
                "username": (viewer or {}).get("username", ""),
                "display_name": (viewer or {}).get("display_name", ""),
                "is_admin": bool((viewer or {}).get("is_admin")),
            },
            "counts": {
                "tasks": len(tasks),
                "agents": len(agents),
                "events": len(activity),
                "deliverables": len(deliverables),
                "checks": len(checks["checks"]),
            },
        },
        "overview": overview,
        "agents": agents,
        "tasks": views,
        "workflow": workflow,
        "activity": activity,
        "deliverables": {
            "files": deliverables,
            "git": git_view(),
            "counts": {
                "total": len(deliverables),
                "linked": sum(1 for item in deliverables if item["task_id"]),
                "approved": sum(1 for item in deliverables
                                if item["review_status"] == "approved"),
                "unlinked": sum(1 for item in deliverables if not item["task_id"]),
            },
        },
        "qa": checks,
        "approvals": approvals,
        "settings": settings,
    }


def fingerprint() -> str:
    """Cheap change signal for SSE: task mtimes + ledger high-water marks."""
    parts: list[str] = []
    try:
        files = sorted(TASKS_DIR.glob("T-*.json")) if TASKS_DIR.exists() else []
        parts.append(f"tasks={len(files)}")
        if files:
            parts.append(f"taskmtime={max(path.stat().st_mtime_ns for path in files)}")
    except OSError:
        parts.append("tasks=err")
    rows = _query(
        "SELECT (SELECT COALESCE(MAX(id),0) FROM ops_events) AS ev, "
        "(SELECT COALESCE(MAX(id),0) FROM ops_checks) AS ck, "
        "(SELECT COALESCE(MAX(updated_at),'') FROM ops_agents) AS ag")
    if rows:
        parts.append(f"ev={rows[0].get('ev')} ck={rows[0].get('ck')} ag={rows[0].get('ag')}")
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# owner approval action
# ---------------------------------------------------------------------------

def set_owner_approval(task_id: str, decision: str, *, actor: str,
                       note: str = "") -> dict:
    """Write an owner decision into the task contract with an audit trail."""
    if not TASK_ID_RE.match(task_id or ""):
        raise FileNotFoundError(f"task not found: {task_id}")
    path = TASKS_DIR / f"{task_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"task not found: {task_id}")
    task = _read_json(path)
    if not isinstance(task, dict) or task.get("task_id") != task_id:
        raise ValueError("task contract is not readable")
    if decision not in ("grant", "reject"):
        raise ValueError("decision must be grant or reject")
    if task.get("status") != "APPROVED":
        raise ValueError(
            f"{task_id} is {task.get('status')}; owner approval requires APPROVED")
    stamp = now_iso()
    task["owner_approval"] = "GRANTED" if decision == "grant" else "REJECTED"
    task["owner_approval_evidence"] = (
        f"owner decision recorded from Command Center by {actor}"
        + (f": {note}" if note else ""))
    task["owner_approval_granted_at"] = stamp
    task.setdefault("history", []).append({
        "at": stamp,
        "action": "owner-approval-grant" if decision == "grant"
                  else "owner-approval-reject",
        "from": task.get("status"),
        "to": task.get("status"),
        "by": actor,
        "details": {"note": note, "source": "command-center"},
    })
    task["updated_at"] = stamp
    _atomic_write_json(path, task)
    record_event(actor, "owner-approval",
                 f"{task_id} owner approval {task['owner_approval'].lower()}",
                 task_id=task_id, severity="info",
                 detail={"decision": decision, "note": note[:500]})
    return task


# ---------------------------------------------------------------------------
# allowlisted validation
# ---------------------------------------------------------------------------

def validate_registry() -> dict:
    """Run only the repository's own stdlib validation command."""
    started = time.monotonic()
    command = [sys.executable, str(ROOT / "scripts" / "agent_handoff.py"), "validate"]
    try:
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                              timeout=30, shell=False)
        duration = int((time.monotonic() - started) * 1000)
        output = ((proc.stdout or "") + (proc.stderr or "")).strip()
        status = "pass" if proc.returncode == 0 else "fail"
        summary = output.splitlines()[-1] if output else (
            "validation passed" if status == "pass" else "validation failed")
        return {
            "name": "handoff-validate",
            "status": status,
            "summary": summary[:500],
            "output": output[:20000],
            "duration_ms": duration,
            "command": "python scripts/agent_handoff.py validate",
            "returncode": proc.returncode,
        }
    except (OSError, subprocess.SubprocessError) as exc:
        duration = int((time.monotonic() - started) * 1000)
        return {
            "name": "handoff-validate",
            "status": "error",
            "summary": f"validation could not run: {exc}"[:500],
            "output": str(exc)[:20000],
            "duration_ms": duration,
            "command": "python scripts/agent_handoff.py validate",
            "returncode": None,
        }


def commit_sha() -> str:
    try:
        proc = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=5,
                              shell=False)
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""
