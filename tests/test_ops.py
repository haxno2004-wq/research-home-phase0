"""Ops Desk tests — scope, sub-agents, master decisions, store and notifier.

All HTTP tests use a local fake server on 127.0.0.1; no external network is
contacted.  Database tests use temporary files.  The live research database is
never modified.
"""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from ops.agents import DataGuardAgent, FlowAgent, SecurityAgent, SentinelAgent
from ops.agents.base import check
from ops.cli import main as cli_main
from ops.config import (AgentSettings, AISettings, ConfigError,
                        DEFAULT_AGENTS, NotificationSettings, OpsConfig,
                        TargetConfig, Thresholds, load_config)
from ops.http import HttpClient, ScopeError
from ops.master import MasterAgent
from ops.models import AgentResult, Check, now_iso
from ops.notify import Notifier
from ops.report import build_report, write_report
from ops.runner import Runner
from ops.store import OpsStore
from research_hub import db

MONITOR_USER = "monitor"
MONITOR_PASSWORD = "correct horse battery"
CSRF = "fake-csrf"
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
}


def make_config(tmp_path: Path, base_url: str = "http://127.0.0.1:9",
                *, monitor: bool = False, latency_ms: int = 60000,
                min_severity: str = "high", channel: str = "log",
                research_db: Path | None = None) -> OpsConfig:
    return OpsConfig(
        target=TargetConfig(name="test-hub", base_url=base_url,
                            allowed_hosts=("127.0.0.1", "localhost"),
                            timeout_seconds=5),
        agents={name: AgentSettings(True, 300) for name in DEFAULT_AGENTS},
        thresholds=Thresholds(latency_ms=latency_ms, disk_free_mb=50,
                              backup_max_age_hours=48, tls_warn_days=21,
                              log_error_threshold=3, resolve_after_ok=2),
        notifications=NotificationSettings(
            channel=channel, min_severity=min_severity, renotify_hours=6,
            digest_hour_utc=-1),
        ai=AISettings(enabled=False),
        db_path=tmp_path / "ops.db",
        report_dir=tmp_path / "ops-reports",
        log_path=tmp_path / "ops.log",
        research_db=research_db or (tmp_path / "research_hub.db"),
        sentinel_db=tmp_path / "sentinel.db",
        backup_dir=tmp_path / "backups",
        app_log=tmp_path / "research_hub.log",
        monitor_user=MONITOR_USER if monitor else "",
        monitor_password=MONITOR_PASSWORD if monitor else "",
    )


class FakeHub:
    def __init__(self, *, expose: bool = False,
                 setup_required: bool = False):
        self.expose = expose
        self.setup_required = setup_required
        self.sessions: set[str] = set()
        self.login_calls = 0
        self.logout_calls = 0
        self.requests: list[str] = []


class FakeHandler(BaseHTTPRequestHandler):
    server_version = "FakeHub/1.0"

    def log_message(self, *args):
        pass

    def _cookies(self) -> dict[str, str]:
        raw = self.headers.get("Cookie", "")
        result = {}
        for part in raw.split(";"):
            if "=" in part:
                name, value = part.strip().split("=", 1)
                result[name] = value
        return result

    def _send(self, status: int, body: bytes = b"",
              content_type: str = "application/json",
              set_cookies: list[str] | None = None) -> None:
        self.send_response(status)
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        cookies = self._cookies()
        for cookie in set_cookies or []:
            self.send_header("Set-Cookie", cookie)
        if "rh_csrf" not in cookies and not any(
                cookie.startswith("rh_csrf=") for cookie in set_cookies or []):
            self.send_header("Set-Cookie", f"rh_csrf={CSRF}; Path=/; SameSite=Lax")
        if self.path.rstrip("/") == "/healthz":
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _json(self, status: int, payload) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"))

    def _authed(self) -> bool:
        return self._cookies().get("rh_session", "") in self.server.state.sessions

    def do_GET(self):  # noqa: N802 - stdlib handler API
        state: FakeHub = self.server.state
        path = self.path.split("?", 1)[0]
        state.requests.append(f"GET {path}")
        if path == "/.env" and state.expose:
            self._send(200, b"GEMINI_API_KEY=fake-value\n", "text/plain")
            return
        if path in ("/.env", "/data/research_hub.db", "/data/haxno.db",
                    "/.git/config", "/research_hub/__pycache__/app.cpython-312.pyc"):
            self._send(404, b"not found", "text/plain")
            return
        if path == "/":
            html = (b"<!doctype html><html><body><div id=\"appShell\">"
                    b"HAXNO Research Hub</div></body></html>")
            self._send(200, html, "text/html; charset=utf-8")
            return
        if path == "/healthz":
            self._json(200, {"status": "ok", "version": "test"})
            return
        if path == "/static/app.js":
            self._send(200, b"/*" + b"x" * 2000 + b"*/", "text/javascript")
            return
        if path == "/static/style.css":
            self._send(200, b"/*" + b"y" * 2000 + b"*/", "text/css")
            return
        if path == "/api/auth/state":
            self._json(200, {"setup_required": state.setup_required,
                             "authenticated": self._authed()})
            return
        if path == "/api/auth/me":
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            self._json(200, {"username": MONITOR_USER, "is_admin": False})
            return
        if path == "/api/papers":
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            self._json(200, [])
            return
        if path == "/api/summary":
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            self._json(200, {"total_papers": 0})
            return
        if path == "/api/sentinel/status":
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            self._json(200, {"watchdog_configured": True})
            return
        if path == "/api/admin/users":
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            self._json(403, {"detail": "Administrator required"})
            return
        self._send(404, b"not found", "text/plain")

    def do_POST(self):  # noqa: N802 - stdlib handler API
        state: FakeHub = self.server.state
        path = self.path.split("?", 1)[0]
        state.requests.append(f"POST {path}")
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            payload = {}
        if path == "/api/auth/login":
            state.login_calls += 1
            if (payload.get("username") == MONITOR_USER
                    and payload.get("password") == MONITOR_PASSWORD):
                token = f"sess-{state.login_calls}"
                state.sessions.add(token)
                self._send(
                    200, json.dumps({"user": {
                        "username": MONITOR_USER, "is_admin": False,
                    }}).encode("utf-8"), "application/json",
                    set_cookies=[f"rh_session={token}; Path=/; HttpOnly; "
                                 f"SameSite=Lax"])
                return
            self._json(401, {"detail": "Incorrect username/email or password"})
            return
        if path == "/api/auth/logout":
            state.logout_calls += 1
            if not self._authed():
                self._json(401, {"detail": "Authentication required"})
                return
            if self.headers.get("X-CSRF-Token", "") != self._cookies().get(
                    "rh_csrf", ""):
                self._json(403, {"detail": "CSRF token missing or invalid"})
                return
            state.sessions.clear()
            self._send(200, b'{"ok": true}', "application/json",
                       set_cookies=["rh_session=; Path=/; Max-Age=0"])
            return
        self._send(404, b"not found", "text/plain")


@contextmanager
def running_hub(**kwargs):
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
    server.state = FakeHub(**kwargs)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield (f"http://127.0.0.1:{server.server_address[1]}", server.state)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


OPS_ENV = (
    "RH_OPS_BASE_URL", "RH_OPS_ALLOWED_HOSTS", "RH_OPS_TARGET_NAME",
    "RH_OPS_NOTIFY", "RH_OPS_MIN_SEVERITY", "RH_OPS_NTFY_TOPIC",
    "RH_OPS_TELEGRAM_BOT_TOKEN", "RH_OPS_TELEGRAM_CHAT_ID",
    "RH_OPS_WEBHOOK_URL", "RH_OPS_MONITOR_USER", "RH_OPS_MONITOR_PASSWORD",
    "RH_OPS_AI_TRIAGE", "RH_OPS_ALLOW_RESTART", "RH_RESTART_CMD",
)


def clear_ops_env(monkeypatch):
    for name in OPS_ENV:
        monkeypatch.delenv(name, raising=False)


# ---------- configuration and scope ----------

def test_config_rejects_unlisted_target(tmp_path, monkeypatch):
    clear_ops_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("RH_OPS_BASE_URL", "https://research.example.org")
    monkeypatch.setenv("RH_OPS_ALLOWED_HOSTS", "127.0.0.1,localhost")
    with pytest.raises(ConfigError):
        load_config(path)


def test_config_rejects_invalid_port(tmp_path, monkeypatch):
    clear_ops_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("RH_OPS_BASE_URL", "http://127.0.0.1:notaport")
    monkeypatch.setenv("RH_OPS_ALLOWED_HOSTS", "127.0.0.1")
    with pytest.raises(ConfigError):
        load_config(path)


def test_config_never_exposes_secrets(tmp_path, monkeypatch):
    clear_ops_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("RH_OPS_BASE_URL", "https://research.example.org")
    monkeypatch.setenv("RH_OPS_ALLOWED_HOSTS", "research.example.org")
    monkeypatch.setenv("RH_OPS_NOTIFY", "ntfy")
    monkeypatch.setenv("RH_OPS_NTFY_TOPIC", "super-secret-topic")
    monkeypatch.setenv("RH_OPS_MONITOR_USER", "monitor")
    monkeypatch.setenv("RH_OPS_MONITOR_PASSWORD", "secret-password")
    config = load_config(path)
    public = config.public_dict()
    dumped = json.dumps(public)
    assert "super-secret-topic" not in dumped
    assert "secret-password" not in dumped
    assert public["notifications"]["ntfy_configured"] is True
    assert public["monitor_account_configured"] is True


def test_http_scope_lock():
    client = HttpClient("http://127.0.0.1:9", ("127.0.0.1",))
    assert client._url("/healthz") == "http://127.0.0.1:9/healthz"
    with pytest.raises(ScopeError):
        client._url("http://localhost:9/healthz")
    with pytest.raises(ScopeError):
        client._url("https://127.0.0.1:9/healthz")
    with pytest.raises(ScopeError):
        client._url("/../secret")


# ---------- security agent ----------

def test_security_headers_and_boundaries(tmp_path):
    with running_hub() as (base_url, state):
        result = SecurityAgent().run(make_config(tmp_path, base_url))
    by_key = {item.key: item for item in result.checks}
    assert by_key["security.header.csp"].status == "ok"
    assert by_key["security.shell"].status == "ok"
    assert by_key["security.header.xfo"].status == "ok"
    assert by_key["security.header.nosniff"].status == "ok"
    assert by_key["security.health_cache"].status == "ok"
    assert by_key["security.exposure"].status == "ok"
    assert by_key["security.auth_boundary"].status == "ok"
    assert by_key["security.tls"].status == "skip"
    assert by_key["security.monitor_login"].status == "skip"
    assert result.status == "ok"
    assert state.login_calls == 0


def test_security_flags_exposed_env_file(tmp_path):
    with running_hub(expose=True) as (base_url, _state):
        result = SecurityAgent().run(make_config(tmp_path, base_url))
    by_key = {item.key: item for item in result.checks}
    exposure = by_key["security.exposure"]
    assert exposure.status == "fail"
    assert exposure.severity == "critical"
    assert "/.env" in exposure.detail
    assert result.severity == "critical"


def test_security_authenticated_checks_use_one_login(tmp_path):
    with running_hub() as (base_url, state):
        result = SecurityAgent().run(
            make_config(tmp_path, base_url, monitor=True))
    by_key = {item.key: item for item in result.checks}
    assert by_key["security.monitor_login"].status == "ok"
    assert by_key["security.session_cookie"].status == "ok"
    assert by_key["security.role_boundary"].status == "ok"
    assert by_key["security.csrf"].status == "ok"
    assert state.login_calls == 1  # no second login for the role check
    assert state.logout_calls == 2


# ---------- flow agent ----------

def test_flow_journey_passes(tmp_path):
    with running_hub() as (base_url, state):
        result = FlowAgent().run(make_config(tmp_path, base_url, monitor=True))
    by_key = {item.key: item for item in result.checks}
    assert set(by_key) == {
        "flow.health", "flow.shell", "flow.static_app", "flow.static_css",
        "flow.auth_state", "flow.login", "flow.session", "flow.summary",
        "flow.papers", "flow.sentinel", "flow.logout",
    }
    assert all(item.status == "ok" for item in result.checks), result.to_dict()
    assert state.login_calls == 1
    assert state.logout_calls == 1


def test_flow_flags_open_setup(tmp_path):
    with running_hub(setup_required=True) as (base_url, _state):
        result = FlowAgent().run(make_config(tmp_path, base_url))
    by_key = {item.key: item for item in result.checks}
    assert by_key["flow.auth_state"].status == "fail"
    assert by_key["flow.auth_state"].severity == "critical"


def test_flow_skips_authenticated_checks_without_monitor(tmp_path):
    with running_hub() as (base_url, _state):
        result = FlowAgent().run(make_config(tmp_path, base_url))
    by_key = {item.key: item for item in result.checks}
    assert by_key["flow.login"].status == "skip"
    assert by_key["flow.logout"].status == "skip"


# ---------- data guard ----------

def test_data_guard_checks_schema_backup_and_logs(tmp_path, monkeypatch):
    research_db = tmp_path / "research.db"
    monkeypatch.setattr(db, "DB_PATH", research_db)
    db.init_db()
    from research_hub import sentinel
    sentinel.create_backup(research_db, tmp_path / "backups")
    config = make_config(tmp_path, research_db=research_db)
    config.app_log.write_text(
        "Traceback (most recent call last):\nValueError: x\n" * 3,
        encoding="utf-8")
    result = DataGuardAgent().run(config)
    by_key = {item.key: item for item in result.checks}
    assert by_key["data_guard.schema"].status == "ok"
    assert by_key["data_guard.foreign_keys"].status == "ok"
    assert by_key["data_guard.orphans"].status == "ok"
    assert by_key["data_guard.backup"].status == "ok"
    assert by_key["data_guard.logs"].status == "fail"
    assert by_key["data_guard.logs"].severity == "high"


def test_data_guard_flags_missing_database(tmp_path):
    result = DataGuardAgent().run(make_config(tmp_path))
    by_key = {item.key: item for item in result.checks}
    assert by_key["data_guard.database"].status == "fail"
    assert by_key["data_guard.database"].severity == "critical"


# ---------- sentinel wrapper ----------

def test_sentinel_agent_wraps_existing_watchdog(tmp_path, monkeypatch):
    research_db = tmp_path / "research.db"
    monkeypatch.setattr(db, "DB_PATH", research_db)
    db.init_db()
    with running_hub() as (base_url, _state):
        config = make_config(tmp_path, base_url, research_db=research_db)
        result = SentinelAgent().run(config)
    by_key = {item.key: item for item in result.checks}
    assert result.error == ""
    assert by_key["sentinel.service"].status == "ok"
    assert by_key["sentinel.database"].status == "ok"
    # The first run finds no fresh backup and self-heals by creating one; the
    # wrapper records the action without opening a backup incident.
    assert by_key["sentinel.backup"].status == "ok"
    assert any("backup" in action for action in result.actions)
    assert (tmp_path / "sentinel.db").exists()


# ---------- store, master, notifier ----------

class RecordingNotifier:
    channel = "log"

    def __init__(self):
        self.sent: list[dict] = []

    def send(self, title, message, severity, incident_id=None,
             kind="incident", force=False):
        self.sent.append({"title": title, "message": message,
                          "severity": severity, "incident_id": incident_id,
                          "kind": kind, "force": force})
        return {"channel": "log", "status": "logged", "detail": "test log"}


def test_store_incident_lifecycle_and_lock(tmp_path):
    store = OpsStore(tmp_path / "ops.db")
    store.init()
    incident, event = store.upsert_incident(
        agent="security", check_key="security.header.csp", target="test",
        severity="high", title="CSP missing", detail="first")
    assert event == "opened"
    again, event = store.upsert_incident(
        agent="security", check_key="security.header.csp", target="test",
        severity="high", title="CSP missing", detail="second")
    assert event == "updated"
    assert again["id"] == incident["id"]
    assert again["occurrences"] == 2

    escalated, event = store.upsert_incident(
        agent="security", check_key="security.header.csp", target="test",
        severity="critical", title="CSP missing", detail="worse")
    assert event == "escalated"
    assert escalated["severity"] == "critical"

    acked = store.set_incident_status(incident["id"], "acknowledged",
                                      actor="test", note="checking")
    assert acked["status"] == "acknowledged"

    first = store.record_check(escalated["fingerprint"], "fail",
                               resolve_after_ok=2)
    assert first["consecutive_ok"] == 0
    assert store.record_check(escalated["fingerprint"], "ok", 2)[
        "resolved"] is None
    resolved = store.record_check(escalated["fingerprint"], "ok", 2)["resolved"]
    assert resolved is not None

    assert store.acquire_lock("owner-a", ttl_seconds=60) is True
    assert store.acquire_lock("owner-b", ttl_seconds=60) is False
    store.release_lock("owner-a")
    assert store.acquire_lock("owner-b", ttl_seconds=60) is True


def test_master_dedupes_notifies_and_resolves(tmp_path):
    store = OpsStore(tmp_path / "ops.db")
    store.init()
    config = make_config(tmp_path, min_severity="high")
    notifier = RecordingNotifier()
    master = MasterAgent(store, notifier, config)

    failing = AgentResult(
        agent="security", finished_at=now_iso(),
        checks=[Check("security.header.csp", "Content-Security-Policy",
                      "fail", "high", "CSP missing")])
    first = master.decide([failing])
    assert first["opened"] == 1
    assert first["notified"] == 1
    assert len(notifier.sent) == 1
    assert notifier.sent[0]["kind"] == "incident"

    second = master.decide([failing])
    assert second["updated"] == 1
    assert second["notified"] == 0  # re-notification window has not elapsed
    assert len(notifier.sent) == 1

    low = AgentResult(
        agent="flow", finished_at=now_iso(),
        checks=[Check("flow.slow", "Slow page", "warn", "low", "slow")])
    third = master.decide([low])
    assert third["opened"] == 1
    assert third["notified"] == 0  # below min_severity=high
    assert len(notifier.sent) == 1

    healthy = AgentResult(
        agent="security", finished_at=now_iso(),
        checks=[Check("security.header.csp", "Content-Security-Policy", "ok")])
    assert master.decide([healthy])["resolved"] == 0
    final = master.decide([healthy])
    assert final["resolved"] == 1
    assert notifier.sent[-1]["kind"] == "resolution"
    assert notifier.sent[-1]["force"] is True


def test_runner_retries_errored_agent_sooner(tmp_path):
    config = make_config(tmp_path)
    runner = Runner(config)
    now = datetime.now(timezone.utc)
    runner.store.set_agent_state("security", "error")
    assert runner._due("security", now + timedelta(seconds=60)) is False
    assert runner._due("security", now + timedelta(seconds=125)) is True
    runner.store.set_agent_state("security", "ok")
    assert runner._due("security", now + timedelta(seconds=125)) is False


def test_notifier_log_and_dry_run(tmp_path):
    settings = NotificationSettings(channel="log", min_severity="high")
    notifier = Notifier(settings, tmp_path / "ops.log")
    result = notifier.send("High alert", "A test message", "high")
    assert result["status"] == "logged"
    content = (tmp_path / "ops_notifications.log").read_text(encoding="utf-8")
    assert "High alert" in content
    assert "A test message" in content

    ntfy = NotificationSettings(channel="ntfy", min_severity="high",
                                ntfy_topic="test-topic")
    dry = Notifier(ntfy, tmp_path / "ops.log").send_test(confirm=False)
    assert dry["status"] == "dry-run"
    assert dry["channel"] == "ntfy"


def test_report_has_no_local_paths(tmp_path):
    store = OpsStore(tmp_path / "ops.db")
    store.init()
    run_id = store.start_run("test")
    store.upsert_incident(
        agent="security", check_key="security.header.csp", target="test",
        severity="high", title="CSP missing", detail="header absent")
    store.finish_run(run_id, "warn", "one incident")
    config = make_config(tmp_path)
    report = build_report(store, config)
    dumped = json.dumps(report)
    assert str(tmp_path) not in dumped
    result = write_report(store, config)
    report_dir = tmp_path / "ops-reports"
    assert (report_dir / result["json"]).exists()
    assert str(tmp_path) not in (
        report_dir / result["json"]).read_text(encoding="utf-8")


# ---------- CLI ----------

def test_cli_config_is_sanitized(tmp_path, monkeypatch, capsys):
    clear_ops_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("RH_OPS_MONITOR_USER", "monitor")
    monkeypatch.setenv("RH_OPS_MONITOR_PASSWORD", "secret-password")
    code = cli_main(["--config", str(path), "config", "--json"])
    captured = capsys.readouterr()
    assert code == 0
    assert "secret-password" not in captured.out
    assert json.loads(captured.out)["monitor_account_configured"] is True


def test_cli_status_without_state(tmp_path, monkeypatch, capsys):
    clear_ops_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "target": {"base_url": "http://127.0.0.1:9"},
    }), encoding="utf-8")
    monkeypatch.setenv("RH_OPS_DB", str(tmp_path / "missing.db"))
    monkeypatch.setenv("RH_OPS_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("RH_OPS_ALLOWED_HOSTS", "127.0.0.1")
    code = cli_main(["--config", str(path), "status"])
    captured = capsys.readouterr()
    assert code == 0
    assert "No Ops Desk state yet" in captured.out
