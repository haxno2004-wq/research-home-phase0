"""Phase 7 tests: invite-only accounts, isolation, CSRF and account controls.

All network access is mocked or absent. These tests cover the ownership
boundary between accounts, one-time/expiring/revocable invites, role guards,
double-submit CSRF enforcement, sign-in and registration throttling, and the
local ZIP export / irreversible deletion path.
"""
import base64
import io
import json
import zipfile
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from research_hub import auth, db, storage
from research_hub.app import app

PASSWORD = "correct horse battery"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    return TestClient(app)


def _csrf(client):
    client.headers["X-CSRF-Token"] = client.cookies.get("rh_csrf")


@pytest.fixture()
def admin(client):
    res = client.post("/api/auth/setup", json={
        "username": "haxno", "password": PASSWORD, "display_name": "Dr. Admin"})
    assert res.status_code == 200, res.text
    _csrf(client)
    return client


def _paper(client, title="Owned paper"):
    res = client.post("/api/papers", json={"title": title, "authors": "T. Tester"})
    assert res.status_code == 200, res.text
    return res.json()


def _upload(client, name="manuscript.pdf", content=b"%PDF-1.4 phase seven",
            **overrides):
    body = {"filename": name, "content_b64": base64.b64encode(content).decode()}
    body.update(overrides)
    res = client.post("/api/documents", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def _invite(client, days=7, note="phase seven"):
    res = client.post("/api/admin/invites", json={"days": days, "note": note})
    assert res.status_code == 200, res.text
    return res.json()


def _register(code, username="second"):
    second = TestClient(app)
    res = second.post("/api/auth/register", json={
        "code": code, "username": username, "password": PASSWORD,
        "display_name": "Dr. Second"})
    assert res.status_code == 200, res.text
    _csrf(second)
    return second


# ---------------- ownership isolation ----------------

def test_papers_and_documents_are_isolated_between_accounts(admin):
    paper = _paper(admin)
    doc = _upload(admin, paper_id=paper["id"])
    invite = _invite(admin)
    second = _register(invite["code"])

    assert second.get("/api/papers").json() == []
    assert second.get(f"/api/papers/{paper['id']}").status_code == 404
    assert second.patch(f"/api/papers/{paper['id']}",
                        json={"title": "stolen"}).status_code == 404
    assert second.get(f"/api/documents/{doc['id']}/download").status_code == 404

    mine = _paper(second, "Second paper")
    assert admin.get(f"/api/papers/{mine['id']}").status_code == 404
    assert [p["id"] for p in admin.get("/api/papers").json()] == [paper["id"]]


def test_library_and_comparison_data_are_scoped(admin):
    invite = _invite(admin)
    second = _register(invite["code"])

    item = admin.post("/api/lit/library", json={
        "title": "Admin-only literature item", "authors": "A. Author",
        "year": 2024}).json()
    assert item["id"]
    assert second.get("/api/lit/library").json()["items"] == []

    matrix = admin.post("/api/comparisons", json={
        "title": "Admin matrix", "columns": ["Method", "Sample"]}).json()
    assert second.get(f"/api/comparisons/{matrix['id']}").status_code == 404


# ---------------- invite lifecycle ----------------

def test_invite_is_one_time(admin):
    invite = _invite(admin)
    _register(invite["code"])
    reuse = TestClient(app).post("/api/auth/register", json={
        "code": invite["code"], "username": "third", "password": PASSWORD})
    assert reuse.status_code == 422
    assert "already been used" in reuse.json()["detail"]


def test_invite_can_be_revoked(admin):
    invite = _invite(admin)
    assert admin.post(f"/api/admin/invites/{invite['id']}/revoke").status_code == 200
    res = TestClient(app).post("/api/auth/register", json={
        "code": invite["code"], "username": "third", "password": PASSWORD})
    assert res.status_code == 422
    assert "revoked" in res.json()["detail"]


def test_invite_expiry_is_enforced(admin):
    invite = _invite(admin, days=1)
    con = db.connect()
    try:
        with con:
            con.execute("UPDATE invites SET expires_at = ? WHERE id = ?",
                        ((datetime.now(timezone.utc) - timedelta(minutes=1))
                         .isoformat(timespec="seconds"), invite["id"]))
    finally:
        con.close()
    res = TestClient(app).post("/api/auth/register", json={
        "code": invite["code"], "username": "third", "password": PASSWORD})
    assert res.status_code == 422
    assert "expired" in res.json()["detail"]


def test_registration_is_throttled_by_ip(admin):
    bad = TestClient(app)
    for _ in range(auth.REGISTER_MAX_ATTEMPTS):
        res = bad.post("/api/auth/register", json={
            "code": "hx_not-a-real-code", "username": "third",
            "password": PASSWORD})
        assert res.status_code == 422
    blocked = bad.post("/api/auth/register", json={
        "code": "hx_not-a-real-code", "username": "third", "password": PASSWORD})
    assert blocked.status_code == 429


# ---------------- roles ----------------

def test_researcher_cannot_use_admin_routes(admin):
    invite = _invite(admin)
    second = _register(invite["code"])
    assert second.get("/api/admin/users").status_code == 403
    assert second.post("/api/admin/invites", json={"days": 7}).status_code == 403
    assert second.get("/api/admin/audit").status_code == 403


def test_admin_can_promote_and_demote(admin):
    invite = _invite(admin)
    second = _register(invite["code"])
    uid = second.get("/api/auth/me").json()["id"]

    assert admin.patch(f"/api/admin/users/{uid}/role",
                       json={"is_admin": True}).status_code == 200
    assert second.get("/api/admin/users").status_code == 200
    assert admin.patch(f"/api/admin/users/{uid}/role",
                       json={"is_admin": False}).status_code == 200
    assert second.get("/api/admin/users").status_code == 403


def test_last_admin_cannot_be_demoted(admin):
    uid = admin.get("/api/auth/me").json()["id"]
    res = admin.patch(f"/api/admin/users/{uid}/role",
                      json={"is_admin": False})
    assert res.status_code == 422
    assert "cannot remove your own" in res.json()["detail"]


def test_admin_audit_records_actions(admin):
    _invite(admin)
    entries = admin.get("/api/admin/audit").json()["entries"]
    assert any(e["action"] == "invite.create" for e in entries)
    assert all("password" not in (e.get("detail") or "").lower()
               for e in entries)


# ---------------- CSRF ----------------

def test_csrf_is_required_for_state_changes(admin):
    del admin.headers["X-CSRF-Token"]
    assert admin.post("/api/papers", json={"title": "No token"}).status_code == 403
    admin.headers["X-CSRF-Token"] = "wrong"
    assert admin.post("/api/papers", json={"title": "Wrong token"}).status_code == 403
    _csrf(admin)
    assert admin.post("/api/papers", json={"title": "Right token"}).status_code == 200


def test_csrf_exempts_first_run_and_login(admin):
    anon = TestClient(app)
    assert anon.post("/api/auth/login", json={
        "username": "haxno", "password": PASSWORD}).status_code == 200
    assert anon.post("/api/auth/setup", json={
        "username": "other", "password": PASSWORD}).status_code == 409


# ---------------- throttling ----------------

def test_login_throttle_blocks_after_five_failures(admin):
    anon = TestClient(app)
    for _ in range(auth.LOGIN_MAX_FAILURES):
        assert anon.post("/api/auth/login", json={
            "username": "haxno", "password": "wrong-password"}).status_code == 401
    blocked = anon.post("/api/auth/login", json={
        "username": "haxno", "password": PASSWORD})
    assert blocked.status_code == 429


# ---------------- export and deletion ----------------

def test_account_export_is_a_local_zip_with_data_and_files(admin):
    paper = _paper(admin)
    _upload(admin, paper_id=paper["id"], content=b"%PDF-1.4 export me")
    res = admin.get("/api/account/export")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/zip")
    with zipfile.ZipFile(io.BytesIO(res.content)) as archive:
        names = archive.namelist()
        assert "data.json" in names and "README.txt" in names
        assert any(n.startswith("documents/") and n.endswith(".pdf")
                   for n in names)
        data = json.loads(archive.read("data.json"))
    assert data["account"]["username"] == "haxno"
    assert "password_hash" not in data["account"]
    assert data["papers"][0]["id"] == paper["id"]


def test_deletion_requires_password_and_removes_files(admin):
    invite = _invite(admin)
    second = _register(invite["code"])
    paper = _paper(second, "To be deleted")
    doc = _upload(second, paper_id=paper["id"], content=b"%PDF-1.4 delete me")
    stored = list(storage.DOCS_DIR.iterdir())
    assert stored

    assert second.post("/api/account/delete",
                       json={"password": "wrong"}).status_code == 403
    res = second.post("/api/account/delete", json={"password": PASSWORD})
    assert res.status_code == 200, res.text
    assert res.json()["deleted"] is True
    assert res.json()["files_removed"] == 1
    assert list(storage.DOCS_DIR.iterdir()) == []
    assert second.get("/api/auth/me").status_code == 401

    login = TestClient(app).post("/api/auth/login", json={
        "username": "second", "password": PASSWORD})
    assert login.status_code == 401
    assert admin.get("/api/papers").json() == []
    # audit entries are retained as security records
    entries = admin.get("/api/admin/audit").json()["entries"]
    assert any(e["action"] == "invite.create" for e in entries)


def test_last_admin_deletion_is_blocked_while_others_exist(admin):
    invite = _invite(admin)
    _register(invite["code"])
    res = admin.post("/api/account/delete", json={"password": PASSWORD})
    assert res.status_code == 422
    assert "Promote another administrator" in res.json()["detail"]
