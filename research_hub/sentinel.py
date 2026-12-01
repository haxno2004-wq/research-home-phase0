"""Sentinel Layer 1 — deterministic operations watchdog (stdlib only).

What it may do automatically (safe self-heal):
- create a consistent SQLite backup when the latest one is stale or missing;
- delete expired sessions and expired search-cache rows;
- rotate the application log when it grows past a size limit;
- run an **operator-supplied** restart command after repeated health failures,
  with a threshold, cooldown and daily cap.

What it never does:
- edit code, configuration, schema, papers, documents or user records;
- delete real research data or old backups;
- call an AI provider or transmit manuscripts, emails, names or tokens;
- auto-deploy or apply patches.

Every check and action is written to ``data/sentinel.db``.  The watchdog runs
outside the web process, so it can still act when the app is unhealthy:

    python -m research_hub.sentinel check
    python -m research_hub.sentinel loop --interval 300

Exit codes: 0 healthy, 1 warning, 2 critical.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib import error, request

from core.config import DATA_DIR, LOGS_DIR

SENTINEL_DB = Path(os.environ.get("RH_SENTINEL_DB") or (DATA_DIR / "sentinel.db"))
BACKUP_DIR = Path(os.environ.get("RH_BACKUP_DIR") or (DATA_DIR / "backups"))
HEALTH_URL = os.environ.get("RH_HEALTH_URL", "http://127.0.0.1:8001/healthz")
FAIL_THRESHOLD = int(os.environ.get("RH_SENTINEL_FAIL_THRESHOLD", "3"))
RESTART_COOLDOWN_MIN = int(os.environ.get("RH_SENTINEL_RESTART_COOLDOWN_MIN", "30"))
MAX_RESTARTS_PER_DAY = int(os.environ.get("RH_SENTINEL_MAX_RESTARTS_PER_DAY", "2"))
BACKUP_MAX_AGE_HOURS = float(os.environ.get("RH_SENTINEL_BACKUP_MAX_AGE_HOURS", "48"))
MIN_FREE_MB = int(os.environ.get("RH_SENTINEL_MIN_FREE_MB", "500"))
LOG_ROTATE_BYTES = int(os.environ.get("RH_SENTINEL_LOG_ROTATE_BYTES",
                                      str(5 * 1024 * 1024)))
APP_LOG = Path(os.environ.get("RH_APP_LOG") or (LOGS_DIR / "research_hub.log"))
RESTART_CMD = os.environ.get("RH_RESTART_CMD", "").strip()

SCHEMA = """
CREATE TABLE IF NOT EXISTS sentinel_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sentinel_incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER,
    created_at TEXT NOT NULL,
    level TEXT NOT NULL,
    check_name TEXT NOT NULL,
    message TEXT NOT NULL,
    action TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sentinel_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None = None) -> str:
    return (dt or _now()).isoformat(timespec="seconds")


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _connect(path: str | Path) -> sqlite3.Connection:
    con = sqlite3.connect(str(path), timeout=10)
    con.row_factory = sqlite3.Row
    return con


def init_db(path: str | Path | None = None) -> Path:
    target = Path(path or SENTINEL_DB)
    target.parent.mkdir(parents=True, exist_ok=True)
    con = _connect(target)
    try:
        with con:
            con.executescript(SCHEMA)
    finally:
        con.close()
    return target


# ---------- state and incident storage ----------

def get_state(key: str, default: str = "", path: str | Path | None = None) -> str:
    init_db(path)
    con = _connect(path or SENTINEL_DB)
    try:
        row = con.execute("SELECT value FROM sentinel_state WHERE key = ?",
                          (key,)).fetchone()
        return row["value"] if row else default
    finally:
        con.close()


def set_state(key: str, value: str, path: str | Path | None = None) -> None:
    init_db(path)
    con = _connect(path or SENTINEL_DB)
    try:
        with con:
            con.execute(
                "INSERT INTO sentinel_state(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)))
    finally:
        con.close()


def record_incident(level: str, check_name: str, message: str,
                    action: str = "", run_id: int | None = None,
                    path: str | Path | None = None) -> None:
    init_db(path)
    con = _connect(path or SENTINEL_DB)
    try:
        with con:
            con.execute(
                "INSERT INTO sentinel_incidents"
                "(run_id,created_at,level,check_name,message,action) "
                "VALUES(?,?,?,?,?,?)",
                (run_id, _iso(), level, check_name, message, action))
    finally:
        con.close()


# ---------- individual checks ----------

def check_health(url: str, timeout: float = 5.0) -> dict:
    started = time.monotonic()
    try:
        with request.urlopen(url, timeout=timeout) as response:
            body = response.read(65536)
            status_code = response.status
        payload = json.loads(body.decode("utf-8"))
        healthy = status_code == 200 and payload.get("status") == "ok"
        return {
            "ok": healthy,
            "http_status": status_code,
            "service_status": payload.get("status"),
            "version": payload.get("version"),
            "detail": f"HTTP {status_code}; service status "
                      f"{payload.get('status', 'unknown')}",
            "latency_ms": round((time.monotonic() - started) * 1000),
        }
    except (error.URLError, TimeoutError, OSError, ValueError) as exc:
        return {
            "ok": False,
            "http_status": None,
            "service_status": None,
            "version": None,
            "detail": f"{type(exc).__name__}: {exc}",
            "latency_ms": round((time.monotonic() - started) * 1000),
        }


def db_quick_check(db_path: str | Path) -> dict:
    path = Path(db_path)
    if not path.exists():
        return {"ok": False, "detail": "database file not found"}
    try:
        uri = f"file:{path.as_posix()}?mode=ro"
        con = sqlite3.connect(uri, uri=True, timeout=10)
        try:
            row = con.execute("PRAGMA quick_check").fetchone()
            result = row[0] if row else "no result"
        finally:
            con.close()
        return {"ok": result == "ok", "detail": str(result)}
    except sqlite3.Error as exc:
        return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}


def disk_status(path: str | Path, min_free_mb: int | None = None) -> dict:
    target = Path(path)
    probe = target if target.exists() else target.parent
    try:
        usage = shutil.disk_usage(str(probe))
    except OSError as exc:
        return {"ok": False, "free_mb": None, "total_mb": None,
                "detail": f"{type(exc).__name__}: {exc}"}
    free_mb = usage.free // (1024 * 1024)
    threshold = MIN_FREE_MB if min_free_mb is None else min_free_mb
    return {
        "ok": free_mb >= threshold,
        "free_mb": free_mb,
        "total_mb": usage.total // (1024 * 1024),
        "threshold_mb": threshold,
        "detail": f"{free_mb} MB free (threshold {threshold} MB)",
    }


def backup_status(backup_dir: str | Path | None = None,
                  max_age_hours: float | None = None) -> dict:
    directory = Path(backup_dir or BACKUP_DIR)
    limit = BACKUP_MAX_AGE_HOURS if max_age_hours is None else max_age_hours
    files = sorted(directory.glob("research_hub_*.db"),
                   key=lambda p: p.stat().st_mtime, reverse=True) \
        if directory.exists() else []
    if not files:
        return {"exists": False, "ok": False, "path": None, "age_hours": None,
                "detail": "no backup found"}
    latest = files[0]
    age_hours = round((time.time() - latest.stat().st_mtime) / 3600, 1)
    return {
        "exists": True,
        "ok": age_hours <= limit,
        "path": str(latest),
        "age_hours": age_hours,
        "detail": f"latest backup is {age_hours} h old",
    }


def create_backup(db_path: str | Path, backup_dir: str | Path | None = None) -> Path:
    source = Path(db_path)
    if not source.exists():
        raise FileNotFoundError(f"database not found: {source}")
    directory = Path(backup_dir or BACKUP_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    stamp = _now().strftime("%Y%m%dT%H%M%S%fZ")
    destination = directory / f"research_hub_{stamp}.db"
    src = sqlite3.connect(str(source), timeout=30)
    dst = sqlite3.connect(str(destination))
    failed = False
    try:
        with dst:
            src.backup(dst)
    except Exception:
        failed = True
        raise
    finally:
        src.close()
        dst.close()
        if failed:
            try:
                destination.unlink()
            except OSError:
                pass
    check = db_quick_check(destination)
    if not check["ok"]:
        try:
            destination.unlink()
        except OSError:
            pass
        raise RuntimeError(f"backup verification failed: {check['detail']}")
    return destination


def purge_expired(db_path: str | Path, now: datetime | None = None) -> dict:
    """Delete expired sessions and expired search-cache rows only."""
    path = Path(db_path)
    if not path.exists():
        return {"ok": False, "sessions": 0, "cache": 0,
                "detail": "database not found"}
    stamp = _iso(now)
    con = sqlite3.connect(str(path), timeout=15)
    try:
        with con:
            sessions = con.execute(
                "DELETE FROM sessions WHERE expires_at < ?", (stamp,)).rowcount
            cache = con.execute(
                "DELETE FROM search_cache WHERE expires_at < ?",
                (stamp,)).rowcount
    except sqlite3.Error as exc:
        return {"ok": False, "sessions": 0, "cache": 0,
                "detail": f"{type(exc).__name__}: {exc}"}
    finally:
        con.close()
    return {"ok": True, "sessions": sessions or 0, "cache": cache or 0,
            "detail": "expired sessions and cache purged"}


def rotate_log(log_path: str | Path | None = None,
               max_bytes: int | None = None) -> bool:
    path = Path(log_path or APP_LOG)
    limit = LOG_ROTATE_BYTES if max_bytes is None else max_bytes
    if not path.exists() or path.stat().st_size <= limit:
        return False
    rotated = path.with_name(path.name + ".1")
    os.replace(path, rotated)
    return True


def restart_allowed(state: dict, now: datetime,
                    threshold: int | None = None,
                    cooldown_minutes: int | None = None,
                    max_per_day: int | None = None) -> tuple[bool, str]:
    threshold = FAIL_THRESHOLD if threshold is None else threshold
    cooldown = RESTART_COOLDOWN_MIN if cooldown_minutes is None else cooldown_minutes
    cap = MAX_RESTARTS_PER_DAY if max_per_day is None else max_per_day
    try:
        failures = int(state.get("health_failures", "0") or 0)
    except (TypeError, ValueError):
        failures = 0
    if failures < threshold:
        return False, f"health failures {failures} below threshold {threshold}"
    last = _parse_dt(state.get("restart_last_at", ""))
    if last and now - last < timedelta(minutes=cooldown):
        return False, f"cooldown active until {_iso(last + timedelta(minutes=cooldown))}"
    day = now.date().isoformat()
    used = 0
    if state.get("restart_day") == day:
        try:
            used = int(state.get("restart_count_day", "0") or 0)
        except (TypeError, ValueError):
            used = 0
    if used >= cap:
        return False, f"daily restart cap {cap} reached"
    return True, "allowed"


def parse_restart_command(raw: str | None) -> list[str] | None:
    """Parse an operator-supplied restart command. JSON array preferred.

    A bare string is treated as a single executable path; no shell is used.
    """
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    if text.startswith("["):
        parsed = json.loads(text)
        if not isinstance(parsed, list) or not parsed or \
                not all(isinstance(item, str) for item in parsed):
            raise ValueError("restart command JSON must be a non-empty list of strings")
        return parsed
    if os.name == "nt":
        # Windows paths frequently contain spaces; require JSON for arguments.
        return [text]
    return shlex.split(text, posix=True) or None


def _default_runner(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, text=True, timeout=30,
                          check=False)


# ---------- orchestration ----------

def run_check(*, db_path: str | Path | None = None,
              sentinel_db: str | Path | None = None,
              backup_dir: str | Path | None = None,
              health_url: str | None = None,
              restart_cmd: list[str] | None = None,
              min_free_mb: int | None = None,
              backup_max_age_hours: float | None = None,
              health_timeout: float = 5.0,
              app_log: str | Path | None = None,
              command_runner=None,
              now: datetime | None = None) -> dict:
    """Run one deterministic check cycle and return a JSON-safe summary."""
    from research_hub import db as hub_db  # local import avoids cycles in tests

    current = now or _now()
    hub_path = Path(db_path or hub_db.DB_PATH)
    sentinel_path = init_db(sentinel_db)
    runner = command_runner or _default_runner
    checks: list[dict] = []
    actions: list[str] = []
    critical = False
    warning = False

    con = _connect(sentinel_path)
    try:
        with con:
            cursor = con.execute(
                "INSERT INTO sentinel_runs(started_at,status,summary) "
                "VALUES(?,?,?)", (_iso(current), "running", ""))
            run_id = cursor.lastrowid
    finally:
        con.close()

    def add(name: str, level: str, message: str, action: str = "") -> None:
        nonlocal critical, warning
        checks.append({"check": name, "level": level, "message": message,
                       "action": action})
        if level == "critical":
            critical = True
        elif level == "warn":
            warning = True
        if level != "ok" or action:
            record_incident(level, name, message, action, run_id, sentinel_path)

    # 1. Service health + bounded restart.
    health = check_health(health_url or HEALTH_URL, timeout=health_timeout)
    if health["ok"]:
        set_state("health_failures", "0", sentinel_path)
        add("service", "ok", health["detail"])
    else:
        try:
            failures = int(get_state("health_failures", "0", sentinel_path)) + 1
        except ValueError:
            failures = 1
        set_state("health_failures", str(failures), sentinel_path)
        detail = f"{health['detail']} (consecutive failures: {failures})"
        state = {
            "health_failures": str(failures),
            "restart_last_at": get_state("restart_last_at", "", sentinel_path),
            "restart_day": get_state("restart_day", "", sentinel_path),
            "restart_count_day": get_state("restart_count_day", "0", sentinel_path),
        }
        if restart_cmd:
            allowed, reason = restart_allowed(state, current)
            if allowed:
                # Record the attempt before running it, so a failing command
                # still respects the cooldown and daily cap.
                day = current.date().isoformat()
                try:
                    used = int(get_state("restart_count_day", "0", sentinel_path))
                except ValueError:
                    used = 0
                if get_state("restart_day", "", sentinel_path) != day:
                    used = 0
                set_state("restart_day", day, sentinel_path)
                set_state("restart_count_day", str(used + 1), sentinel_path)
                set_state("restart_last_at", _iso(current), sentinel_path)
                try:
                    result = runner(restart_cmd)
                    ok = result.returncode == 0
                    output = (result.stderr or result.stdout or "").strip()[:300]
                    action = f"restart command exit {result.returncode}" + \
                             (f": {output}" if output else "")
                except Exception as exc:  # operator command must never crash us
                    ok = False
                    action = f"restart command failed: {type(exc).__name__}: {exc}"
                if ok:
                    set_state("health_failures", "0", sentinel_path)
                    actions.append(action)
                    add("service", "critical", detail, action)
                else:
                    actions.append(action)
                    add("service", "critical", detail, action)
            else:
                add("service", "critical",
                    f"{detail}; auto-restart not run ({reason})")
        else:
            add("service", "critical",
                f"{detail}; no restart command configured — manual action needed")

    # 2. Database integrity.
    db_check = db_quick_check(hub_path)
    add("database", "ok" if db_check["ok"] else "critical",
        f"quick_check: {db_check['detail']}")

    # 3. Disk space.
    disk = disk_status(hub_path.parent, min_free_mb)
    add("disk", "ok" if disk["ok"] else "warn", disk["detail"])

    # 4. Backup freshness; create one when stale or missing.
    backup = backup_status(backup_dir, backup_max_age_hours)
    if backup["ok"]:
        add("backup", "ok", backup["detail"])
    elif hub_path.exists():
        try:
            created = create_backup(hub_path, backup_dir)
            action = f"created verified backup {created.name}"
            actions.append(action)
            add("backup", "warn", backup["detail"], action)
            backup = backup_status(backup_dir, backup_max_age_hours)
        except Exception as exc:
            add("backup", "critical",
                f"{backup['detail']}; backup failed: {type(exc).__name__}: {exc}")
    else:
        add("backup", "critical", "database missing; backup not possible")

    # 5. Expired sessions and cache only.
    purged = purge_expired(hub_path, current)
    if not purged["ok"]:
        add("cleanup", "warn", f"cleanup skipped: {purged['detail']}")
    elif purged["sessions"] or purged["cache"]:
        action = f"purged {purged['sessions']} sessions and " \
                 f"{purged['cache']} cache rows"
        actions.append(action)
        add("cleanup", "ok", purged["detail"], action)
    else:
        add("cleanup", "ok", "nothing expired")

    # 6. Optional log rotation.
    try:
        rotated = rotate_log(app_log)
    except OSError as exc:
        rotated = False
        add("logs", "warn", f"log rotation failed: {type(exc).__name__}: {exc}")
    else:
        if rotated:
            action = f"rotated {Path(app_log or APP_LOG).name}"
            actions.append(action)
            add("logs", "ok", "log rotated", action)

    status = "critical" if critical else ("warn" if warning else "ok")
    summary_bits = [f"{c['check']}={c['level']}" for c in checks]
    summary = "; ".join(summary_bits) + \
              (f" | actions: {len(actions)}" if actions else "")
    con = _connect(sentinel_path)
    try:
        with con:
            con.execute(
                "UPDATE sentinel_runs SET finished_at=?, status=?, summary=? "
                "WHERE id=?", (_iso(), status, summary, run_id))
    finally:
        con.close()

    return {
        "status": status,
        "run_id": run_id,
        "started_at": _iso(current),
        "checks": checks,
        "actions": actions,
        "health": health,
        "database": db_check,
        "disk": disk,
        "backup": backup,
        "summary": summary,
    }


# ---------- read-only reporting ----------

def status_report(*, sentinel_db: str | Path | None = None,
                  db_path: str | Path | None = None,
                  backup_dir: str | Path | None = None) -> dict:
    from research_hub import db as hub_db

    path = Path(sentinel_db or SENTINEL_DB)
    hub_path = Path(db_path or hub_db.DB_PATH)
    backup = backup_status(backup_dir)
    if backup.get("path"):
        # Never expose server directories through the API/UI.
        backup["path"] = Path(backup["path"]).name
    base = {
        "watchdog_configured": path.exists(),
        "last_run": None,
        "incidents": [],
        "critical_logged": 0,
        "warning_logged": 0,
        "disk": disk_status(hub_path.parent),
        "backup": backup,
        "command": "python -m research_hub.sentinel check",
    }
    if not path.exists():
        base["detail"] = ("Sentinel has not run yet. Run the command above "
                          "from the project directory.")
        return base
    con = _connect(path)
    try:
        run = con.execute(
            "SELECT * FROM sentinel_runs ORDER BY id DESC LIMIT 1").fetchone()
        incidents = con.execute(
            "SELECT * FROM sentinel_incidents ORDER BY id DESC LIMIT 10"
        ).fetchall()
        critical = con.execute(
            "SELECT COUNT(*) AS n FROM sentinel_incidents "
            "WHERE level='critical'").fetchone()["n"]
        warning = con.execute(
            "SELECT COUNT(*) AS n FROM sentinel_incidents "
            "WHERE level='warn'").fetchone()["n"]
    finally:
        con.close()
    base["last_run"] = dict(run) if run else None
    base["incidents"] = [dict(row) for row in incidents]
    base["critical_logged"] = critical or 0
    base["warning_logged"] = warning or 0
    return base


def health_payload(*, version: str, db_path: str | Path,
                   started_at: float, min_free_mb: int = 100) -> dict:
    database = db_quick_check(db_path)
    disk = disk_status(Path(db_path).parent, min_free_mb)
    return {
        "service": "haxno-research-hub",
        "status": "ok" if database["ok"] and disk["ok"] else "degraded",
        "version": version,
        "database": database,
        "disk": disk,
        "uptime_seconds": max(0, int(time.time() - started_at)),
        "time": _iso(),
    }


# ---------- CLI ----------

def _print_result(result: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=2))
        return
    print(f"Sentinel: {result['status'].upper()} (run {result['run_id']})")
    for check in result["checks"]:
        mark = {"ok": "OK", "warn": "WARN", "critical": "CRIT"}[check["level"]]
        print(f"  [{mark:4}] {check['check']}: {check['message']}")
        if check.get("action"):
            print(f"         action: {check['action']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m research_hub.sentinel",
        description="Deterministic Research Hub watchdog (Layer 1)")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--db", help="path to research_hub.db")
        p.add_argument("--sentinel-db", help="path to sentinel.db")
        p.add_argument("--backup-dir", help="backup directory")
        p.add_argument("--health-url", help="health endpoint URL")
        p.add_argument("--restart-cmd", help="JSON array restart command")
        p.add_argument("--min-free-mb", type=int, help="disk warning threshold")
        p.add_argument("--backup-max-age-hours", type=float,
                       help="warn when the latest backup is older")
        p.add_argument("--json", action="store_true", help="JSON output")

    check_parser = sub.add_parser("check", help="run one check cycle")
    add_common(check_parser)
    check_parser.add_argument("--health-timeout", type=float, default=5.0)

    loop_parser = sub.add_parser("loop", help="run checks forever")
    add_common(loop_parser)
    loop_parser.add_argument("--interval", type=int, default=300,
                             help="seconds between checks (default 300)")

    backup_parser = sub.add_parser("backup", help="create a verified backup now")
    backup_parser.add_argument("--db", help="path to research_hub.db")
    backup_parser.add_argument("--backup-dir", help="backup directory")

    status_parser = sub.add_parser("status", help="show the latest stored status")
    status_parser.add_argument("--db", help="path to research_hub.db")
    status_parser.add_argument("--sentinel-db", help="path to sentinel.db")
    status_parser.add_argument("--backup-dir", help="backup directory")
    status_parser.add_argument("--json", action="store_true", help="JSON output")

    args = parser.parse_args(argv)

    if args.command == "status":
        report = status_report(sentinel_db=args.sentinel_db, db_path=args.db,
                               backup_dir=args.backup_dir)
        print(json.dumps(report, indent=2))
        return 0

    if args.command == "backup":
        from research_hub import db as hub_db
        path = create_backup(args.db or hub_db.DB_PATH, args.backup_dir)
        print(f"Verified backup: {path}")
        return 0

    restart_raw = args.restart_cmd if args.restart_cmd is not None else RESTART_CMD
    common = dict(
        db_path=args.db,
        sentinel_db=args.sentinel_db,
        backup_dir=args.backup_dir,
        health_url=args.health_url,
        restart_cmd=parse_restart_command(restart_raw),
        min_free_mb=args.min_free_mb,
        backup_max_age_hours=args.backup_max_age_hours,
    )
    if args.command == "check":
        result = run_check(health_timeout=args.health_timeout, **common)
        _print_result(result, args.json)
        return {"ok": 0, "warn": 1, "critical": 2}[result["status"]]

    # loop
    try:
        while True:
            result = run_check(**common)
            _print_result(result, args.json)
            time.sleep(max(30, args.interval))
    except KeyboardInterrupt:
        print("Sentinel stopped.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
