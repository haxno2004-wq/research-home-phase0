import sqlite3
from datetime import datetime, timezone
from core.config import DB_PATH, ensure_directories

def connect():
    ensure_directories()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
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
            status TEXT NOT NULL,
            message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        """)

def upsert_project(project):
    with connect() as con:
        con.execute("""
        INSERT INTO projects(id,name,description,status) VALUES(?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET
          name=excluded.name, description=excluded.description, status=excluded.status
        """, (project["id"], project["name"], project.get("description",""), project.get("status","starter")))

def list_projects():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM projects ORDER BY id")]

def record_task(module_id, status, message=""):
    stamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with connect() as con:
        cur = con.execute(
            "INSERT INTO task_runs(module_id,status,message,created_at) VALUES(?,?,?,?)",
            (module_id, status, message, stamp))
        return cur.lastrowid

def recent_runs(limit=20):
    with connect() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM task_runs ORDER BY id DESC LIMIT ?", (int(limit),))]
