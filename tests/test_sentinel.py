"""Sentinel Layer 1 tests — deterministic watchdog and health probe.

All tests use temporary databases and backup directories; the live
``data/research_hub.db`` is never touched.
"""
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from research_hub import db, sentinel, storage
from research_hub.app import app

NOW = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def paths(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "documents")
    monkeypatch.setattr(sentinel, "APP_LOG", tmp_path / "research_hub.log")
    db.init_db()
    return {
        "db": tmp_path / "research.db",
        "sentinel": tmp_path / "sentinel.db",
        "backups": tmp_path / "backups",
        "log": tmp_path / "research_hub.log",
    }


def _insert_session(path, expires_at, sid="s1"):
    con = sqlite3.connect(path)
    try:
        with con:
            con.execute(
                "INSERT INTO sessions(id,user_id,created_at,expires_at,revoked_at) "
                "VALUES(?,?,?,?,?)",
                (sid, "u1", sentinel._iso(NOW), sentinel._iso(expires_at), ""))
    finally:
        con.close()


def _insert_cache(path, expires_at, key="c1"):
    con = sqlite3.connect(path)
    try:
        with con:
            con.execute(
                "INSERT INTO search_cache"
                "(key,provider,payload,retrieved_at,expires_at) "
                "VALUES(?,?,?,?,?)",
                (key, "openalex", "[]", sentinel._iso(NOW),
                 sentinel._iso(expires_at)))
    finally:
        con.close()


def test_healthz_reports_database_and_no_store(paths):
    client = TestClient(app)
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"]["ok"] is True
    assert body["version"] == app.version
    assert body["service"] == "haxno-research-hub"
    assert response.headers["cache-control"] == "no-store"
    assert "path" not in body["database"]


def test_sentinel_status_requires_authentication(paths):
    client = TestClient(app)
    assert client.get("/api/sentinel/status").status_code == 401


def test_status_report_before_first_run(paths):
    report = sentinel.status_report(
        sentinel_db=paths["sentinel"], db_path=paths["db"],
        backup_dir=paths["backups"])
    assert report["watchdog_configured"] is False
    assert report["last_run"] is None
    assert report["incidents"] == []
    assert "sentinel check" in report["command"]


def test_purge_removes_only_expired_sessions_and_cache(paths):
    _insert_session(paths["db"], NOW - timedelta(hours=1), sid="expired")
    _insert_session(paths["db"], NOW + timedelta(days=1), sid="valid")
    _insert_cache(paths["db"], NOW - timedelta(hours=1), key="expired")
    _insert_cache(paths["db"], NOW + timedelta(hours=1), key="valid")

    result = sentinel.purge_expired(paths["db"], now=NOW)
    assert result["sessions"] == 1
    assert result["cache"] == 1

    con = sqlite3.connect(paths["db"])
    try:
        sessions = {row[0] for row in con.execute("SELECT id FROM sessions")}
        cache = {row[0] for row in con.execute("SELECT key FROM search_cache")}
    finally:
        con.close()
    assert sessions == {"valid"}
    assert cache == {"valid"}


def test_purge_reports_failure_on_uninitialised_database(tmp_path):
    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()
    result = sentinel.purge_expired(empty, now=NOW)
    assert result["ok"] is False
    assert "no such table" in result["detail"].lower()
    assert result["sessions"] == 0 and result["cache"] == 0

    missing = sentinel.purge_expired(tmp_path / "missing.db", now=NOW)
    assert missing["ok"] is False
    assert missing["detail"] == "database not found"


def test_backup_is_verified_copy(paths):
    con = sqlite3.connect(paths["db"])
    try:
        with con:
            con.execute("CREATE TABLE marker(value TEXT)")
            con.execute("INSERT INTO marker(value) VALUES('kept')")
    finally:
        con.close()

    created = sentinel.create_backup(paths["db"], paths["backups"])
    assert created.exists()
    assert created.parent == paths["backups"]

    con = sqlite3.connect(created)
    try:
        assert con.execute("SELECT value FROM marker").fetchone()[0] == "kept"
    finally:
        con.close()


def test_restart_decision_threshold_cooldown_and_cap():
    below = {"health_failures": "2"}
    assert sentinel.restart_allowed(below, NOW)[0] is False

    ready = {"health_failures": "3"}
    assert sentinel.restart_allowed(ready, NOW)[0] is True

    cooling = {
        "health_failures": "3",
        "restart_last_at": sentinel._iso(NOW - timedelta(minutes=5)),
    }
    allowed, reason = sentinel.restart_allowed(cooling, NOW)
    assert allowed is False
    assert "cooldown" in reason

    capped = {
        "health_failures": "3",
        "restart_day": NOW.date().isoformat(),
        "restart_count_day": "2",
    }
    allowed, reason = sentinel.restart_allowed(capped, NOW)
    assert allowed is False
    assert "cap" in reason


def test_run_check_healthy_creates_backup_and_logs_actions(paths, monkeypatch):
    _insert_session(paths["db"], NOW - timedelta(hours=1), sid="expired")
    _insert_cache(paths["db"], NOW - timedelta(hours=1), key="expired")
    monkeypatch.setattr(sentinel, "check_health", lambda url, timeout=5: {
        "ok": True, "http_status": 200, "service_status": "ok",
        "version": "test", "detail": "HTTP 200", "latency_ms": 1})

    result = sentinel.run_check(
        db_path=paths["db"], sentinel_db=paths["sentinel"],
        backup_dir=paths["backups"], health_url="http://test/healthz",
        now=NOW)

    # First run warns because no backup existed, then fixes it.
    assert result["status"] == "warn"
    assert any(c["check"] == "database" and c["level"] == "ok"
               for c in result["checks"])
    assert any(c["check"] == "cleanup" and c["action"] for c in result["checks"])
    assert any("created verified backup" in action
               for action in result["actions"])
    assert list(paths["backups"].glob("research_hub_*.db"))

    con = sqlite3.connect(paths["db"])
    try:
        assert con.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM search_cache").fetchone()[0] == 0
    finally:
        con.close()

    report = sentinel.status_report(
        sentinel_db=paths["sentinel"], db_path=paths["db"],
        backup_dir=paths["backups"])
    assert report["watchdog_configured"] is True
    assert report["last_run"]["status"] == "warn"
    assert report["incidents"]
    assert report["backup"]["path"]
    assert "\\" not in report["backup"]["path"]
    assert "/" not in report["backup"]["path"]


def test_repeated_health_failure_runs_restart_once(paths, monkeypatch):
    monkeypatch.setattr(sentinel, "check_health", lambda url, timeout=5: {
        "ok": False, "http_status": 503, "service_status": "degraded",
        "version": None, "detail": "HTTP 503", "latency_ms": 1})
    sentinel.set_state("health_failures", "2", paths["sentinel"])
    calls = []

    def fake_runner(command):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "restarted", "")

    result = sentinel.run_check(
        db_path=paths["db"], sentinel_db=paths["sentinel"],
        backup_dir=paths["backups"], health_url="http://test/healthz",
        restart_cmd=["fake-restart"], command_runner=fake_runner, now=NOW)

    assert result["status"] == "critical"
    assert calls == [["fake-restart"]]
    assert sentinel.get_state("health_failures", "", paths["sentinel"]) == "0"
    assert sentinel.get_state("restart_count_day", "", paths["sentinel"]) == "1"

    # A new failure streak below the threshold must not restart again.
    result = sentinel.run_check(
        db_path=paths["db"], sentinel_db=paths["sentinel"],
        backup_dir=paths["backups"], health_url="http://test/healthz",
        restart_cmd=["fake-restart"], command_runner=fake_runner, now=NOW)
    assert calls == [["fake-restart"]]
    assert "below threshold" in result["checks"][0]["message"] or \
        result["checks"][0]["level"] == "critical"


def test_failed_restart_respects_cooldown(paths, monkeypatch):
    monkeypatch.setattr(sentinel, "check_health", lambda url, timeout=5: {
        "ok": False, "http_status": 503, "service_status": "degraded",
        "version": None, "detail": "HTTP 503", "latency_ms": 1})
    sentinel.set_state("health_failures", "5", paths["sentinel"])
    calls = []

    def fake_runner(command):
        calls.append(command)
        return subprocess.CompletedProcess(command, 1, "", "boom")

    first = sentinel.run_check(
        db_path=paths["db"], sentinel_db=paths["sentinel"],
        backup_dir=paths["backups"], health_url="http://test/healthz",
        restart_cmd=["fake-restart"], command_runner=fake_runner, now=NOW)
    assert first["status"] == "critical"
    assert calls == [["fake-restart"]]

    # Five minutes later the cooldown must block another attempt.
    later = NOW + timedelta(minutes=5)
    second = sentinel.run_check(
        db_path=paths["db"], sentinel_db=paths["sentinel"],
        backup_dir=paths["backups"], health_url="http://test/healthz",
        restart_cmd=["fake-restart"], command_runner=fake_runner, now=later)
    assert calls == [["fake-restart"]]
    assert any("cooldown" in c["message"] for c in second["checks"])
