"""SQLite persistence: projects, task runs, module events and daily metrics.

All modules feed the dashboard through these tables:
- projects      registered modules (auto-synced from the registry)
- task_runs     one row per scheduled/manual run (success/error + task name)
- events        fine-grained log lines emitted by module code
- metrics_daily per-module counters, rolled up per day for the dashboard
"""
import json
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone

from core.config import DB_PATH, ensure_directories


@dataclass
class Project:
    id: str
    name: str
    description: str = ""
    status: str = "starter"

    def to_dict(self):
        return {"id": self.id, "name": self.name,
                "description": self.description, "status": self.status}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _today() -> str:
    return date.today().isoformat()


def connect():
    ensure_directories()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = connect()
    try:
        with con:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'starter'
            );
            CREATE TABLE IF NOT EXISTS task_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT NOT NULL,
                task_name TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL,
                message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                data_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS metrics_daily (
                module_id TEXT NOT NULL,
                day TEXT NOT NULL,
                key TEXT NOT NULL,
                value REAL NOT NULL DEFAULT 0,
                PRIMARY KEY (module_id, day, key)
            );
            """)
            # Migration: databases created before v0.2 lack task_name.
            cols = [r["name"] for r in con.execute("PRAGMA table_info(task_runs)")]
            if cols and "task_name" not in cols:
                con.execute("ALTER TABLE task_runs ADD COLUMN task_name TEXT NOT NULL DEFAULT ''")
    finally:
        con.close()


# ---------- projects ----------

def upsert_project(project_or_id, name=None, description=None, status=None):
    """Accepts either a dict (or Plugin.to_dict()) or positional arguments."""
    if isinstance(project_or_id, dict):
        project = Project(
            id=project_or_id["id"],
            name=project_or_id.get("name", ""),
            description=project_or_id.get("description", ""),
            status=project_or_id.get("status", "starter"),
        )
    else:
        project = Project(id=str(project_or_id), name=name or "",
                          description=description or "", status=status or "starter")
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO projects(id,name,description,status) VALUES(?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, "
                "description=excluded.description, status=excluded.status",
                (project.id, project.name, project.description, project.status))
    finally:
        con.close()


def list_projects():
    con = connect()
    try:
        rows = con.execute("SELECT * FROM projects ORDER BY id").fetchall()
        return [Project(id=r["id"], name=r["name"], description=r["description"],
                        status=r["status"]) for r in rows]
    finally:
        con.close()


# ---------- task runs ----------

def record_task(module_id, task_name, status, message=""):
    con = connect()
    try:
        with con:
            cur = con.execute(
                "INSERT INTO task_runs(module_id,task_name,status,message,created_at) "
                "VALUES(?,?,?,?,?)",
                (module_id, task_name, status, message, _now()))
            return cur.lastrowid
    finally:
        con.close()


def recent_runs(limit=20):
    con = connect()
    try:
        return [dict(r) for r in con.execute(
            "SELECT * FROM task_runs ORDER BY id DESC LIMIT ?", (int(limit),))]
    finally:
        con.close()


# ---------- events (fine-grained module logs) ----------

def record_event(module_id, level, message, data_json="{}"):
    if not isinstance(data_json, str):
        data_json = json.dumps(data_json)
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO events(module_id,level,message,data_json,created_at) "
                "VALUES(?,?,?,?,?)", (module_id, level, message, data_json, _now()))
    finally:
        con.close()


def recent_events(module_id=None, limit=50):
    con = connect()
    try:
        if module_id:
            rows = con.execute(
                "SELECT * FROM events WHERE module_id=? ORDER BY id DESC LIMIT ?",
                (module_id, int(limit))).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


# ---------- metrics (daily counters) ----------

def bump_metric(module_id, key, value=1):
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO metrics_daily(module_id,day,key,value) VALUES(?,?,?,?) "
                "ON CONFLICT(module_id,day,key) DO UPDATE SET value = value + excluded.value",
                (module_id, _today(), key, float(value)))
    finally:
        con.close()


def metrics_summary(days=7):
    con = connect()
    try:
        rows = con.execute(
            "SELECT module_id, key, ROUND(SUM(value),2) AS total, MAX(day) AS last_day "
            "FROM metrics_daily WHERE day >= date('now', ?) "
            "GROUP BY module_id, key ORDER BY module_id, key",
            (f"-{int(days)} days",)).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()
