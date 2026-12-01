"""SQLite state for the Ops Desk.

Everything operational lives in ``data/ops.db``  -  never in the research
database.  Incidents keep only check names, counts, sanitised messages and
remediation text; no papers, documents, usernames, emails, tokens or
manuscript content are stored here.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ops.models import (SEVERITY_ORDER, fingerprint, now_iso, parse_iso,
                        worst_severity)

SCHEMA = """
CREATE TABLE IF NOT EXISTS ops_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL DEFAULT '',
    trigger TEXT NOT NULL DEFAULT 'manual',
    status TEXT NOT NULL DEFAULT 'running',
    summary TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ops_agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    agent TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    checks INTEGER NOT NULL DEFAULT 0,
    incidents_opened INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    actions TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS ops_agent_state (
    agent TEXT PRIMARY KEY,
    last_run_at TEXT NOT NULL DEFAULT '',
    last_status TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ops_incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint TEXT NOT NULL UNIQUE,
    agent TEXT NOT NULL,
    check_key TEXT NOT NULL,
    target TEXT NOT NULL DEFAULT '',
    severity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    title TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    remediation TEXT NOT NULL DEFAULT '',
    evidence TEXT NOT NULL DEFAULT '{}',
    occurrences INTEGER NOT NULL DEFAULT 1,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    last_notified_at TEXT NOT NULL DEFAULT '',
    notify_count INTEGER NOT NULL DEFAULT 0,
    resolved_at TEXT NOT NULL DEFAULT '',
    resolution_note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ops_check_state (
    fingerprint TEXT PRIMARY KEY,
    last_status TEXT NOT NULL,
    consecutive_ok INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ops_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER,
    kind TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT '',
    channel TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ops_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    incident_id INTEGER,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ops_ai_triage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ops_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_runs_run ON ops_agent_runs(run_id);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON ops_incidents(status);
CREATE INDEX IF NOT EXISTS idx_notifications_created
    ON ops_notifications(created_at);
"""


def _incident_dict(row) -> dict | None:
    if row is None:
        return None
    data = dict(row)
    try:
        data["evidence"] = json.loads(data.get("evidence") or "{}")
    except ValueError:
        data["evidence"] = {}
    return data


class OpsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    @contextmanager
    def _db(self):
        con = sqlite3.connect(str(self.path), timeout=20)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def init(self) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(self.path), timeout=20)
        try:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(SCHEMA)
            con.commit()
        finally:
            con.close()
        return self.path

    # ---------- runs ----------

    def start_run(self, trigger: str = "manual") -> int:
        with self._db() as con:
            cursor = con.execute(
                "INSERT INTO ops_runs(started_at, trigger, status) "
                "VALUES(?,?,?)", (now_iso(), trigger, "running"))
            return int(cursor.lastrowid)

    def finish_run(self, run_id: int, status: str, summary: str) -> None:
        with self._db() as con:
            con.execute(
                "UPDATE ops_runs SET finished_at=?, status=?, summary=? "
                "WHERE id=?", (now_iso(), status, summary[:2000], run_id))

    def record_agent_run(self, run_id: int, agent: str, status: str,
                         checks: int, error: str = "",
                         actions: list | None = None) -> None:
        with self._db() as con:
            con.execute(
                "INSERT INTO ops_agent_runs"
                "(run_id,agent,started_at,finished_at,status,checks,error,actions) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (run_id, agent, now_iso(), now_iso(), status, checks,
                 error[:1000], json.dumps(actions or [], ensure_ascii=True)))

    def latest_run(self) -> dict | None:
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_runs ORDER BY id DESC LIMIT 1").fetchone()
            return dict(row) if row else None

    def agent_runs(self, run_id: int) -> list[dict]:
        with self._db() as con:
            rows = con.execute(
                "SELECT * FROM ops_agent_runs WHERE run_id=? ORDER BY id",
                (run_id,)).fetchall()
            return [dict(row) for row in rows]

    def recent_agent_runs(self, limit: int = 20) -> list[dict]:
        with self._db() as con:
            rows = con.execute(
                "SELECT * FROM ops_agent_runs ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 200)),)).fetchall()
            return [dict(row) for row in rows]

    # ---------- agent schedule state ----------

    def get_agent_state(self, agent: str) -> dict:
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_agent_state WHERE agent=?", (agent,)).fetchone()
            return dict(row) if row else {}

    def set_agent_state(self, agent: str, status: str) -> None:
        with self._db() as con:
            con.execute(
                "INSERT INTO ops_agent_state(agent,last_run_at,last_status) "
                "VALUES(?,?,?) ON CONFLICT(agent) DO UPDATE SET "
                "last_run_at=excluded.last_run_at, "
                "last_status=excluded.last_status",
                (agent, now_iso(), status))

    # ---------- incidents ----------

    def get_incident(self, incident_id: int) -> dict | None:
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_incidents WHERE id=?", (incident_id,)).fetchone()
            return _incident_dict(row)

    def get_incident_by_fingerprint(self, fp: str) -> dict | None:
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_incidents WHERE fingerprint=?",
                (fp,)).fetchone()
            return _incident_dict(row)

    def upsert_incident(self, *, agent: str, check_key: str, target: str,
                        severity: str, title: str, detail: str,
                        remediation: str = "",
                        evidence: dict | None = None) -> tuple[dict, str]:
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"invalid severity: {severity}")
        fp = fingerprint(agent, check_key, target)
        now = now_iso()
        evidence_json = json.dumps(evidence or {}, sort_keys=True,
                                   ensure_ascii=True)[:8000]
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_incidents WHERE fingerprint=?",
                (fp,)).fetchone()
            if row is None:
                con.execute(
                    "INSERT INTO ops_incidents"
                    "(fingerprint,agent,check_key,target,severity,status,title,"
                    "detail,remediation,evidence,occurrences,first_seen,last_seen) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (fp, agent, check_key, target, severity, "open",
                     title[:300], detail[:2000], remediation[:1200],
                     evidence_json, 1, now, now))
                event = "opened"
            else:
                event = "updated"
                status = row["status"]
                notify_count = row["notify_count"]
                last_notified = row["last_notified_at"]
                resolved_at = row["resolved_at"]
                resolution_note = row["resolution_note"]
                if status == "resolved":
                    event = "reopened"
                    status = "open"
                    notify_count = 0
                    last_notified = ""
                    resolved_at = ""
                    resolution_note = ""
                elif SEVERITY_ORDER[severity] > SEVERITY_ORDER.get(
                        row["severity"], 0):
                    event = "escalated"
                con.execute(
                    "UPDATE ops_incidents SET severity=?,status=?,title=?,"
                    "detail=?,remediation=?,evidence=?,occurrences=occurrences+1,"
                    "last_seen=?,notify_count=?,last_notified_at=?,"
                    "resolved_at=?,resolution_note=? WHERE fingerprint=?",
                    (severity, status, title[:300], detail[:2000],
                     remediation[:1200], evidence_json, now, notify_count,
                     last_notified, resolved_at, resolution_note, fp))
        return self.get_incident_by_fingerprint(fp), event

    def record_check(self, fp: str, status: str,
                     resolve_after_ok: int = 2) -> dict:
        now = now_iso()
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_check_state WHERE fingerprint=?",
                (fp,)).fetchone()
            if status == "ok":
                streak = (int(row["consecutive_ok"]) + 1
                          if row and row["last_status"] == "ok" else 1)
            else:
                streak = 0
            con.execute(
                "INSERT INTO ops_check_state"
                "(fingerprint,last_status,consecutive_ok,updated_at) "
                "VALUES(?,?,?,?) ON CONFLICT(fingerprint) DO UPDATE SET "
                "last_status=excluded.last_status, "
                "consecutive_ok=excluded.consecutive_ok, "
                "updated_at=excluded.updated_at",
                (fp, status, streak, now))
            resolved = None
            if status == "ok" and streak >= max(1, resolve_after_ok):
                incident = con.execute(
                    "SELECT * FROM ops_incidents WHERE fingerprint=? "
                    "AND status IN ('open','acknowledged')", (fp,)).fetchone()
                if incident:
                    con.execute(
                        "UPDATE ops_incidents SET status='resolved',"
                        "resolved_at=?,resolution_note=?,evidence=evidence "
                        "WHERE id=?",
                        (now, f"{streak} consecutive healthy checks",
                         incident["id"]))
                    resolved = _incident_dict(con.execute(
                        "SELECT * FROM ops_incidents WHERE id=?",
                        (incident["id"],)).fetchone())
                    con.execute(
                        "INSERT INTO ops_audit"
                        "(created_at,actor,action,incident_id,detail) "
                        "VALUES(?,?,?,?,?)",
                        (now, "master", "incident.auto_resolve",
                         incident["id"], f"{streak} consecutive healthy checks"))
            return {"consecutive_ok": streak, "resolved": resolved}

    def set_incident_status(self, incident_id: int, status: str,
                            actor: str = "operator", note: str = "") -> dict:
        if status not in ("open", "acknowledged", "resolved"):
            raise ValueError("status must be open, acknowledged or resolved")
        now = now_iso()
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_incidents WHERE id=?", (incident_id,)).fetchone()
            if row is None:
                raise KeyError(incident_id)
            resolved_at = now if status == "resolved" else ""
            con.execute(
                "UPDATE ops_incidents SET status=?,resolved_at=?,"
                "resolution_note=? WHERE id=?",
                (status, resolved_at, note[:500], incident_id))
            con.execute(
                "INSERT INTO ops_audit"
                "(created_at,actor,action,incident_id,detail) VALUES(?,?,?,?,?)",
                (now, actor, f"incident.{status}", incident_id, note[:500]))
        return self.get_incident(incident_id)

    def list_incidents(self, status: str | None = "active",
                       limit: int = 50) -> list[dict]:
        limit = max(1, min(limit, 500))
        with self._db() as con:
            if status in (None, "all"):
                rows = con.execute(
                    "SELECT * FROM ops_incidents ORDER BY id DESC LIMIT ?",
                    (limit,)).fetchall()
            elif status == "active":
                rows = con.execute(
                    "SELECT * FROM ops_incidents WHERE status IN "
                    "('open','acknowledged') ORDER BY id DESC LIMIT ?",
                    (limit,)).fetchall()
            else:
                rows = con.execute(
                    "SELECT * FROM ops_incidents WHERE status=? "
                    "ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
        items = [_incident_dict(row) for row in rows]
        items.sort(key=lambda item: (SEVERITY_ORDER.get(item["severity"], 0),
                                     item["last_seen"]), reverse=True)
        return items

    def active_counts(self) -> dict:
        with self._db() as con:
            rows = con.execute(
                "SELECT severity, COUNT(*) AS n FROM ops_incidents "
                "WHERE status IN ('open','acknowledged') GROUP BY severity"
            ).fetchall()
        counts = {name: 0 for name in SEVERITY_ORDER}
        for row in rows:
            counts[row["severity"]] = row["n"]
        return counts

    def mark_incident_notified(self, incident_id: int) -> None:
        with self._db() as con:
            con.execute(
                "UPDATE ops_incidents SET last_notified_at=?, "
                "notify_count=notify_count+1 WHERE id=?",
                (now_iso(), incident_id))

    # ---------- notifications / audit / AI ----------

    def record_notification(self, *, incident_id: int | None, kind: str,
                            severity: str, channel: str, status: str,
                            detail: str = "") -> int:
        with self._db() as con:
            cursor = con.execute(
                "INSERT INTO ops_notifications"
                "(incident_id,kind,severity,channel,status,detail,created_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (incident_id, kind, severity, channel, status,
                 detail[:800], now_iso()))
            return int(cursor.lastrowid)

    def recent_notifications(self, limit: int = 20) -> list[dict]:
        with self._db() as con:
            rows = con.execute(
                "SELECT * FROM ops_notifications ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 200)),)).fetchall()
            return [dict(row) for row in rows]

    def audit(self, actor: str, action: str, incident_id: int | None = None,
              detail: str = "") -> None:
        with self._db() as con:
            con.execute(
                "INSERT INTO ops_audit"
                "(created_at,actor,action,incident_id,detail) VALUES(?,?,?,?,?)",
                (now_iso(), actor[:64], action[:120], incident_id, detail[:800]))

    def recent_audit(self, limit: int = 20) -> list[dict]:
        with self._db() as con:
            rows = con.execute(
                "SELECT * FROM ops_audit ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 200)),)).fetchall()
            return [dict(row) for row in rows]

    def get_ai_triage(self, fp: str) -> dict | None:
        with self._db() as con:
            row = con.execute(
                "SELECT * FROM ops_ai_triage WHERE fingerprint=? "
                "ORDER BY id DESC LIMIT 1", (fp,)).fetchone()
            return dict(row) if row else None

    def save_ai_triage(self, fp: str, provider: str, summary: str) -> None:
        with self._db() as con:
            con.execute(
                "INSERT INTO ops_ai_triage(fingerprint,provider,summary,created_at) "
                "VALUES(?,?,?,?)",
                (fp, provider[:40], summary[:2000], now_iso()))

    def count_ai_since(self, since_iso: str) -> int:
        with self._db() as con:
            row = con.execute(
                "SELECT COUNT(*) AS n FROM ops_ai_triage WHERE created_at>=?",
                (since_iso,)).fetchone()
            return int(row["n"] if row else 0)

    # ---------- state and scheduler lock ----------

    def get_state(self, key: str, default: str = "") -> str:
        with self._db() as con:
            row = con.execute(
                "SELECT value FROM ops_state WHERE key=?", (key,)).fetchone()
            return row["value"] if row else default

    def set_state(self, key: str, value: str) -> None:
        with self._db() as con:
            con.execute(
                "INSERT INTO ops_state(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)))

    def acquire_lock(self, owner: str, ttl_seconds: int = 900) -> bool:
        now = datetime.now(timezone.utc)
        with self._db() as con:
            # Serialise the read-then-write so two schedulers cannot both win.
            con.execute("BEGIN IMMEDIATE")
            row = con.execute(
                "SELECT value FROM ops_state WHERE key='lock'").fetchone()
            if row:
                try:
                    current = json.loads(row["value"])
                except ValueError:
                    current = {}
                acquired_at = parse_iso(current.get("at", ""))
                if (current.get("owner") and current.get("owner") != owner
                        and acquired_at
                        and now - acquired_at < timedelta(seconds=ttl_seconds)):
                    return False
            con.execute(
                "INSERT INTO ops_state(key,value) VALUES('lock',?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (json.dumps({"owner": owner, "at": now.isoformat(
                    timespec="seconds")}),))
            return True

    def release_lock(self, owner: str) -> None:
        with self._db() as con:
            row = con.execute(
                "SELECT value FROM ops_state WHERE key='lock'").fetchone()
            if not row:
                return
            try:
                current = json.loads(row["value"])
            except ValueError:
                current = {}
            if current.get("owner") == owner:
                con.execute("DELETE FROM ops_state WHERE key='lock'")

    # ---------- retention ----------

    def prune(self, days: int = 30) -> dict:
        days = max(7, min(days, 3650))
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(days=days)).isoformat(timespec="seconds")
        audit_cutoff = (datetime.now(timezone.utc)
                        - timedelta(days=max(days, 365))
                        ).isoformat(timespec="seconds")
        counts = {}
        with self._db() as con:
            for table, column in (("ops_runs", "started_at"),
                                  ("ops_agent_runs", "started_at"),
                                  ("ops_notifications", "created_at"),
                                  ("ops_ai_triage", "created_at")):
                cursor = con.execute(
                    f"DELETE FROM {table} WHERE {column} < ?", (cutoff,))
                counts[table] = cursor.rowcount or 0
            cursor = con.execute(
                "DELETE FROM ops_audit WHERE created_at < ?", (audit_cutoff,))
            counts["ops_audit"] = cursor.rowcount or 0
            cursor = con.execute(
                "DELETE FROM ops_check_state WHERE updated_at < ?", (cutoff,))
            counts["ops_check_state"] = cursor.rowcount or 0
        return counts


def overall_status(severities) -> str:
    worst = worst_severity(severities)
    if worst == "critical":
        return "critical"
    if worst in ("high", "medium", "low"):
        return "warn"
    return "ok"
