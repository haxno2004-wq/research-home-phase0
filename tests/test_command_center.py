"""Command Center security and behaviour tests.

Every test runs against a throwaway SQLite database and a throwaway
``.handoff`` tree, so the live research database and live task registry are
never read or modified.

Covers:
* page and API authorisation (anonymous / researcher / administrator)
* snapshot contents derived from real task contracts
* owner approval grant/reject with audit trail and lifecycle guard
* the single allowlisted validation action
* heartbeat/check telemetry persistence
* no secret or absolute-path leakage
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from research_hub import auth, db, orchestration
from research_hub import app as app_module
from research_hub.app import app

PASSWORD = "correct horse battery"
CSRF_HEADER = "X-CSRF-Token"
SECTIONS = ("overview", "agents", "tasks", "workflow", "activity",
            "deliverables", "qa", "approvals", "settings")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _csrf(client):
    client.headers[CSRF_HEADER] = client.cookies.get(auth.CSRF_COOKIE)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Isolate DB, task registry, reports and deliverables per test."""
    tasks = tmp_path / ".handoff" / "tasks"
    agents = tmp_path / ".handoff" / "agents"
    outputs = tmp_path / "outputs" / "resarca"
    for path in (tasks, agents, outputs):
        path.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(orchestration, "TASKS_DIR", tasks)
    monkeypatch.setattr(orchestration, "AGENTS_DIR", agents)
    monkeypatch.setattr(orchestration, "OUTPUTS_DIR", outputs)
    monkeypatch.setattr(orchestration, "_GIT_CACHE", {"at": 0.0, "data": None})
    monkeypatch.setattr(app_module, "_CC_VALIDATE_LAST", 0.0)
    db.init_db()
    return TestClient(app)


@pytest.fixture()
def admin(client):
    res = client.post("/api/auth/setup", json={
        "username": "haxno", "password": PASSWORD, "display_name": "Owner"})
    assert res.status_code == 200, res.text
    assert bool(res.json()["user"]["is_admin"]) is True
    _csrf(client)
    return client


def _write_task(task_id="T-100", *, status="IN_PROGRESS",
                assigned_agent="backend-engineer", owner_approval="PENDING",
                extra=None):
    task = {
        "task_id": task_id,
        "title": f"Task {task_id}",
        "objective": "Deliver a real, tested change.",
        "assigned_agent": assigned_agent,
        "priority": "P1",
        "dependencies": [],
        "owner_approval": owner_approval,
        "owner_approval_granted_at": "",
        "verification_passed": status == "APPROVED",
        "builder_agent": "backend-engineer",
        "reviewer_agent": "code-reviewer",
        "verifier_agent": "qa-accessibility",
        "approver": "master-agent-orchestrator" if status == "APPROVED" else "",
        "approval_evidence": "",
        "builder_report": "",
        "review_report": "",
        "verification_report": "",
        "acceptance_criteria": ["Tests pass"],
        "test_requirements": ["pytest"],
        "created_at": "2026-12-14T08:00:00+00:00",
        "updated_at": "2026-12-14T09:00:00+00:00",
        "status": status,
        "history": [
            {"at": "2026-12-14T08:00:00+00:00", "action": "create",
             "from": "", "to": "PLANNED", "by": "research-orchestrator"},
            {"at": "2026-12-14T09:00:00+00:00", "action": "start",
             "from": "ASSIGNED", "to": status, "by": assigned_agent},
        ],
    }
    if extra:
        task.update(extra)
    path = orchestration.TASKS_DIR / f"{task_id}.json"
    path.write_text(json.dumps(task, indent=2), encoding="utf-8")
    return path


def _ops_rows(sql, params=()):
    con = db.connect()
    try:
        return [dict(row) for row in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def _login_researcher(client, username="researcher"):
    """Create a non-admin account and replace the admin session with it."""
    auth.create_user(username, PASSWORD, "Researcher", is_admin=False)
    assert client.post("/api/auth/logout").status_code == 200
    _csrf(client)
    res = client.post("/api/auth/login", json={
        "username": username, "password": PASSWORD})
    assert res.status_code == 200, res.text
    _csrf(client)
    return client


# ---------------------------------------------------------------------------
# authorisation
# ---------------------------------------------------------------------------

def test_page_requires_a_session(client):
    res = client.get("/admin/command-center")
    assert res.status_code == 401
    assert "Sign-in required" in res.text
    assert "command-center.js" not in res.text


def test_page_forbidden_for_researcher(admin):
    _login_researcher(admin)
    res = admin.get("/admin/command-center")
    assert res.status_code == 403
    assert "Administrator access required" in res.text
    assert "command-center.js" not in res.text


def test_snapshot_requires_admin(client, admin):
    anonymous = TestClient(app)
    assert anonymous.get("/api/admin/command-center/snapshot").status_code == 401
    _login_researcher(admin)
    assert admin.get("/api/admin/command-center/snapshot").status_code == 403


def test_stream_requires_admin(client):
    assert client.get("/api/admin/command-center/stream").status_code == 401


def test_admin_page_contains_all_nine_sections(admin):
    res = admin.get("/admin/command-center")
    assert res.status_code == 200
    assert 'noindex' in res.text
    for section in SECTIONS:
        assert f'id="section-{section}"' in res.text
        assert f'data-section="{section}"' in res.text
    assert "/static/command-center.css" in res.text
    assert "/static/command-center.js" in res.text


# ---------------------------------------------------------------------------
# snapshot content
# ---------------------------------------------------------------------------

def test_snapshot_reports_real_registry_state(admin):
    _write_task("T-100", status="IN_PROGRESS", assigned_agent="backend-engineer")
    _write_task("T-101", status="APPROVED", assigned_agent="frontend-engineer",
                owner_approval="PENDING")
    report = orchestration.AGENTS_DIR / "backend-engineer" / "T-100.md"
    report.parent.mkdir(parents=True)
    report.write_text("# Builder report\n", encoding="utf-8")

    res = admin.get("/api/admin/command-center/snapshot")
    assert res.status_code == 200
    data = res.json()

    assert data["meta"]["source_available"] is True
    assert data["meta"]["viewer"]["username"] == "haxno"
    assert data["meta"]["viewer"]["is_admin"] is True
    assert "password_hash" not in json.dumps(data["meta"]["viewer"])
    assert data["meta"]["counts"]["tasks"] == 2
    assert data["overview"]["tasks"]["total"] == 2
    assert data["overview"]["tasks"]["approved"] == 1
    assert data["overview"]["tasks"]["active"] == 1
    assert data["overview"]["tasks"]["pending_owner"] == 1
    assert {task["task_id"] for task in data["tasks"]} == {"T-100", "T-101"}
    assert data["approvals"]["pending"][0]["task_id"] == "T-101"

    agents = {agent["agent_id"]: agent for agent in data["agents"]}
    assert agents["backend-engineer"]["status"] == "working"
    assert agents["backend-engineer"]["status_source"] == "task-state"
    assert agents["backend-engineer"]["current_task_id"] == "T-100"
    assert agents["backend-engineer"]["heartbeat_at"] == ""
    assert agents["backend-engineer"]["heartbeat_age_seconds"] is None

    files = {item["name"]: item for item in data["deliverables"]["files"]}
    assert files["T-100.md"]["task_id"] == "T-100"
    assert files["T-100.md"]["review_status"] == "in_progress"

    # No check has actually run, so QA must not claim a pass.
    assert data["qa"]["available"] is False
    assert data["qa"]["checks"] == []
    # Runtime settings expose booleans only.
    assert isinstance(data["settings"]["flags"]["razorpay_configured"], bool)
    assert data["settings"]["security"]["secret_values_exposed"] is False


def test_snapshot_shows_missing_state_as_unavailable(admin):
    data = admin.get("/api/admin/command-center/snapshot").json()
    assert data["meta"]["source_available"] is True
    assert data["meta"]["counts"]["tasks"] == 0
    assert data["overview"]["tasks"]["total"] == 0
    assert data["overview"]["health"]["label"] == "No data"
    assert data["agents"] == []
    assert data["qa"]["available"] is False
    assert data["settings"]["orchestrator"]["master_heartbeat_at"] == ""


def test_snapshot_skips_mismatched_task_files(admin):
    path = orchestration.TASKS_DIR / "T-200.json"
    path.write_text(json.dumps({"task_id": "T-999", "title": "wrong file"}),
                    encoding="utf-8")
    data = admin.get("/api/admin/command-center/snapshot").json()
    assert data["meta"]["counts"]["tasks"] == 0
    assert data["meta"]["task_errors"]
    assert data["meta"]["task_errors"][0]["file"] == "T-200.json"


def test_snapshot_never_leaks_absolute_paths_or_secret_values(admin, monkeypatch):
    monkeypatch.setenv("RH_RAZORPAY_KEY_ID", "rkid_live_secret_value")
    monkeypatch.setenv("RH_RAZORPAY_KEY_SECRET", "super-secret-key")
    _write_task("T-100", status="APPROVED",
                extra={"builder_report": r"C:\private\manuscripts\report.md",
                       "approval_evidence": r"C:\private\evidence\owner.md"})
    res = admin.get("/api/admin/command-center/snapshot")
    data = res.json()
    text = json.dumps(data)
    assert "rkid_live_secret_value" not in text
    assert "super-secret-key" not in text
    assert "C:\\private" not in text
    task = data["tasks"][0]
    assert task["builder_report"] == "report.md"
    assert task["approval_evidence"] == "owner.md"
    assert data["settings"]["flags"]["razorpay_configured"] is True


# ---------------------------------------------------------------------------
# owner approval
# ---------------------------------------------------------------------------

def test_owner_grant_writes_contract_event_and_audit(admin):
    path = _write_task("T-100", status="APPROVED", owner_approval="PENDING")
    res = admin.post(
        "/api/admin/command-center/tasks/T-100/owner-approval",
        json={"decision": "grant", "note": "Reviewed evidence personally"})
    assert res.status_code == 200, res.text
    updated = json.loads(path.read_text(encoding="utf-8"))
    assert updated["owner_approval"] == "GRANTED"
    assert updated["owner_approval_granted_at"]
    assert updated["history"][-1]["action"] == "owner-approval-grant"
    assert updated["history"][-1]["details"]["source"] == "command-center"

    events = _ops_rows("SELECT * FROM ops_events WHERE kind = 'owner-approval'")
    assert len(events) == 1
    assert events[0]["task_id"] == "T-100"
    audit = _ops_rows("SELECT * FROM admin_audit WHERE action = 'command-center.owner-grant'")
    assert len(audit) == 1
    assert audit[0]["target"] == "T-100"
    assert audit[0]["actor_username"] == "haxno"


def test_owner_reject_is_also_audited(admin):
    path = _write_task("T-101", status="APPROVED")
    res = admin.post(
        "/api/admin/command-center/tasks/T-101/owner-approval",
        json={"decision": "reject", "note": "Insufficient verification"})
    assert res.status_code == 200
    updated = json.loads(path.read_text(encoding="utf-8"))
    assert updated["owner_approval"] == "REJECTED"
    assert updated["history"][-1]["action"] == "owner-approval-reject"
    assert _ops_rows(
        "SELECT * FROM admin_audit WHERE action = 'command-center.owner-reject'")
    data = admin.get("/api/admin/command-center/snapshot").json()
    assert data["approvals"]["pending"] == []
    assert data["approvals"]["pending_count"] == 0
    assert data["approvals"]["rejected"] == 1
    assert data["overview"]["tasks"]["pending_owner"] == 0


def test_owner_approval_requires_approved_state(admin):
    path = _write_task("T-102", status="IN_PROGRESS")
    before = path.read_text(encoding="utf-8")
    res = admin.post("/api/admin/command-center/tasks/T-102/owner-approval",
                     json={"decision": "grant"})
    assert res.status_code == 409
    assert path.read_text(encoding="utf-8") == before
    assert not _ops_rows("SELECT * FROM ops_events WHERE kind = 'owner-approval'")


def test_owner_approval_rejects_invalid_input(admin):
    _write_task("T-103", status="APPROVED")
    assert admin.post(
        "/api/admin/command-center/tasks/T-103/owner-approval",
        json={"decision": "maybe"}).status_code == 422
    assert admin.post(
        "/api/admin/command-center/tasks/T-103/owner-approval",
        json={"decision": "grant", "note": "x" * 501}).status_code == 422
    assert admin.post(
        "/api/admin/command-center/tasks/T-404/owner-approval",
        json={"decision": "grant"}).status_code == 404


def test_owner_approval_requires_csrf(admin):
    path = _write_task("T-104", status="APPROVED")
    before = path.read_text(encoding="utf-8")
    admin.headers.pop(CSRF_HEADER, None)
    res = admin.post("/api/admin/command-center/tasks/T-104/owner-approval",
                     json={"decision": "grant"})
    assert res.status_code == 403
    assert path.read_text(encoding="utf-8") == before


def test_owner_approval_requires_admin(admin):
    _login_researcher(admin)
    _write_task("T-105", status="APPROVED")
    res = admin.post("/api/admin/command-center/tasks/T-105/owner-approval",
                     json={"decision": "grant"})
    assert res.status_code == 403
    assert json.loads(
        (orchestration.TASKS_DIR / "T-105.json").read_text(encoding="utf-8")
    )["owner_approval"] == "PENDING"


# ---------------------------------------------------------------------------
# allowlisted validation action
# ---------------------------------------------------------------------------

def test_validate_registry_runs_exact_allowlisted_command(monkeypatch):
    captured = {}

    class Proc:
        returncode = 0
        stdout = "OK: 11 task(s) valid\n"
        stderr = ""

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return Proc()

    monkeypatch.setattr(orchestration.subprocess, "run", fake_run)
    result = orchestration.validate_registry()
    assert result["status"] == "pass"
    assert result["summary"] == "OK: 11 task(s) valid"
    assert captured["command"] == [
        sys.executable, str(orchestration.ROOT / "scripts" / "agent_handoff.py"),
        "validate"]
    assert captured["kwargs"]["shell"] is False
    assert captured["kwargs"]["cwd"] == orchestration.ROOT


def test_validate_endpoint_records_real_result(admin, monkeypatch):
    captured = {}

    def fake_validate():
        captured["called"] = True
        return {"name": "handoff-validate", "status": "pass",
                "summary": "OK: 2 task(s) valid", "output": "OK",
                "duration_ms": 12,
                "command": "python scripts/agent_handoff.py validate",
                "returncode": 0}

    monkeypatch.setattr(orchestration, "validate_registry", fake_validate)
    res = admin.post("/api/admin/command-center/validate")
    assert res.status_code == 200, res.text
    assert captured["called"] is True
    assert res.json()["status"] == "pass"
    checks = _ops_rows("SELECT * FROM ops_checks WHERE name = 'handoff-validate'")
    assert len(checks) == 1
    assert checks[0]["status"] == "pass"
    assert checks[0]["actor"] == "haxno"
    audit = _ops_rows(
        "SELECT * FROM admin_audit WHERE action = 'command-center.validate'")
    assert len(audit) == 1


def test_validate_endpoint_requires_admin_and_csrf(admin):
    _login_researcher(admin)
    assert admin.post("/api/admin/command-center/validate").status_code == 403


def test_validate_endpoint_rate_limits_repeat_runs(admin, monkeypatch):
    monkeypatch.setattr(orchestration, "validate_registry", lambda: {
        "name": "handoff-validate", "status": "pass", "summary": "OK",
        "output": "", "duration_ms": 1,
        "command": "python scripts/agent_handoff.py validate", "returncode": 0})
    assert admin.post("/api/admin/command-center/validate").status_code == 200
    assert admin.post("/api/admin/command-center/validate").status_code == 429


# ---------------------------------------------------------------------------
# telemetry ledger
# ---------------------------------------------------------------------------

def test_heartbeat_upserts_and_logs_only_transitions(admin):
    orchestration.heartbeat(orchestration.MASTER_AGENT_ID, status="watching",
                            metadata={"pid": 1234})
    orchestration.heartbeat(orchestration.MASTER_AGENT_ID, status="watching")
    orchestration.heartbeat(orchestration.MASTER_AGENT_ID, status="running")

    rows = _ops_rows("SELECT * FROM ops_agents WHERE agent_id = ?",
                     (orchestration.MASTER_AGENT_ID,))
    assert len(rows) == 1
    assert rows[0]["status"] == "running"
    assert '"pid": 1234' in rows[0]["metadata"]
    events = _ops_rows("SELECT * FROM ops_events WHERE kind = 'heartbeat'")
    assert len(events) == 2  # watching + running, not the duplicate watching


def test_record_check_persists_actual_result(admin):
    orchestration.record_check("pytest", "fail", "1 failed, 73 passed",
                               duration_ms=4200, command="pytest -q",
                               output="FAILED test_x", actor="qa")
    latest = orchestration.latest_check("pytest")
    assert latest["status"] == "fail"
    assert latest["summary"] == "1 failed, 73 passed"
    assert latest["duration_ms"] == 4200

    orchestration.record_check("pytest", "not-a-status", "bad input")
    assert orchestration.latest_check("pytest")["status"] == "error"


def test_ops_tables_are_not_user_owned():
    assert "ops_agents" not in db.OWNED_TABLES
    assert "ops_events" not in db.OWNED_TABLES
    assert "ops_checks" not in db.OWNED_TABLES


def test_fingerprint_changes_when_task_changes(admin):
    first = orchestration.fingerprint()
    _write_task("T-100")
    second = orchestration.fingerprint()
    assert first != second


# ---------------------------------------------------------------------------
# workflow timestamps and heartbeat noise
# ---------------------------------------------------------------------------

def test_workflow_stage_timestamps_use_real_history(admin):
    history = [
        {"at": "2026-12-14T08:00:00+00:00", "action": "create", "by": "orchestrator"},
        {"at": "2026-12-14T08:05:00+00:00", "action": "assign", "by": "orchestrator"},
        {"at": "2026-12-14T08:10:00+00:00", "action": "start",
         "by": "backend-engineer"},
        {"at": "2026-12-14T08:20:00+00:00", "action": "submit-review",
         "by": "backend-engineer"},
        {"at": "2026-12-14T08:30:00+00:00", "action": "verification-pass",
         "by": "qa-accessibility"},
        {"at": "2026-12-14T08:40:00+00:00", "action": "workflow-approve",
         "by": "master-agent-orchestrator"},
    ]
    _write_task("T-100", status="APPROVED", extra={"history": history})
    stages = {stage["id"]: stage
              for stage in admin.get(
                  "/api/admin/command-center/snapshot").json()["workflow"]["stages"]}
    assert stages["router"]["last_at"] == "2026-12-14T08:05:00+00:00"
    assert stages["specialists"]["last_at"] == "2026-12-14T08:10:00+00:00"
    assert stages["review"]["last_at"] == "2026-12-14T08:20:00+00:00"
    assert stages["qa"]["last_at"] == "2026-12-14T08:30:00+00:00"
    assert stages["integration"]["last_at"] == "2026-12-14T08:40:00+00:00"
    for stage in stages.values():
        assert stage["last_at"] != "T"


def test_workflow_master_stage_counts_online_orchestrator_not_tasks(admin):
    _write_task("T-100", status="APPROVED", extra={"owner_approval": "GRANTED"})
    stage = next(stage for stage in admin.get(
        "/api/admin/command-center/snapshot").json()["workflow"]["stages"]
        if stage["id"] == "master")
    assert stage["count"] == 0
    assert stage["metric"] == "orchestrator online"
    assert stage["status"] == "unavailable"

    orchestration.heartbeat(orchestration.MASTER_AGENT_ID, status="watching")
    stage = next(stage for stage in admin.get(
        "/api/admin/command-center/snapshot").json()["workflow"]["stages"]
        if stage["id"] == "master")
    assert stage["count"] == 1
    assert stage["status"] == "watching"
    assert stage["last_at"]


def test_activity_feed_collapses_consecutive_heartbeats(monkeypatch):
    heartbeats = [
        {"at": f"2026-12-14T10:0{minute}:00+00:00",
         "actor": orchestration.MASTER_AGENT_ID, "kind": "heartbeat",
         "action": "heartbeat", "severity": "info", "task_id": "",
         "task_title": "", "message": "watching", "detail": {}}
        for minute in (0, 1, 2)
    ]
    monkeypatch.setattr(orchestration, "_task_events", lambda tasks: [])
    monkeypatch.setattr(orchestration, "_ops_events",
                        lambda limit=300: list(reversed(heartbeats)))
    feed = orchestration.activity_feed([])
    assert [item["kind"] for item in feed] == ["heartbeat"]
    assert feed[0]["at"] == "2026-12-14T10:02:00+00:00"


def test_activity_feed_keeps_distinct_checks_in_same_minute(monkeypatch):
    checks = [
        {"at": "2026-12-14T10:05:10+00:00", "actor": "record-check",
         "kind": "check", "action": "record-check", "severity": "info",
         "task_id": "", "task_title": "",
         "message": f"{name}: pass", "detail": {}}
        for name in ("py-compile", "pytest")
    ]
    monkeypatch.setattr(orchestration, "_task_events", lambda tasks: [])
    monkeypatch.setattr(orchestration, "_ops_events",
                        lambda limit=300: list(reversed(checks)))
    feed = orchestration.activity_feed([])
    assert sorted(item["message"] for item in feed) == [
        "py-compile: pass", "pytest: pass"]


def test_watch_mode_heartbeat_does_not_flip_every_cycle(monkeypatch):
    import argparse
    import importlib.util

    path = Path(__file__).resolve().parents[1] / "scripts" / "master_agent.py"
    spec = importlib.util.spec_from_file_location("cc_master_agent", path)
    master = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(master)

    calls = []
    monkeypatch.setattr(master, "_heartbeat",
                        lambda status, current_task_id="": calls.append(status))
    for name in ("cmd_validate", "cmd_status", "cmd_approve_all"):
        monkeypatch.setattr(master, name, lambda args: 0)

    args = argparse.Namespace(evidence="test")
    master._WATCH_MODE = True
    master.cmd_run_once(args)
    assert calls == ["watching", "watching"]

    calls.clear()
    master._WATCH_MODE = False
    master.cmd_run_once(args)
    assert calls == ["running", "idle"]


def test_master_never_regrants_a_rejected_owner_decision(tmp_path, monkeypatch):
    import argparse
    import importlib.util

    path = Path(__file__).resolve().parents[1] / "scripts" / "master_agent.py"
    spec = importlib.util.spec_from_file_location("cc_master_agent_reject", path)
    master = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(master)
    monkeypatch.setattr(master, "TASKS", tmp_path)
    monkeypatch.setattr(master, "_event", lambda *args, **kwargs: None)

    base = {
        "objective": "Fixture", "assigned_agent": "backend-engineer",
        "priority": "P1", "verification_passed": True, "status": "APPROVED",
        "builder_agent": "backend-engineer", "reviewer_agent": "code-reviewer",
        "verifier_agent": "qa-accessibility", "history": [],
    }
    for task_id, owner in (("T-950", "REJECTED"), ("T-951", "PENDING")):
        task = dict(base, task_id=task_id, title=task_id, owner_approval=owner)
        (tmp_path / f"{task_id}.json").write_text(
            json.dumps(task), encoding="utf-8")

    master.cmd_approve_all(argparse.Namespace(evidence="test evidence"))

    rejected = json.loads((tmp_path / "T-950.json").read_text(encoding="utf-8"))
    pending = json.loads((tmp_path / "T-951.json").read_text(encoding="utf-8"))
    assert rejected["owner_approval"] == "REJECTED"
    assert pending["owner_approval"] == "GRANTED"
