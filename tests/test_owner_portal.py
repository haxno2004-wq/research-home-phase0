"""Owner administration portal tests.

Every test uses a throwaway SQLite database, a throwaway document directory and
a throwaway backup directory. The live research database is never touched.

Coverage:
* page and API authorisation (anonymous / researcher / owner)
* double-submit CSRF on owner writes
* encrypted credential storage with no plaintext in responses or database bytes
* account disable/enable, role guards, password reset and session revocation
* session-lifetime, announcement and maintenance-mode effects
* verified backups, integrity checks and audit entries
* notifications derived from real conditions and per-owner read state
* owner rate limiting and manuscript-content privacy
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from research_hub import auth, db, owner, secretstore, sentinel, storage
from research_hub.app import app

PASSWORD = "correct horse battery"
CSRF_HEADER = "X-CSRF-Token"
SECRET_VALUE = "rp_live_owner_portal_test_7f3a91"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Isolate the database, documents, backups, vault key and rate buckets."""
    monkeypatch.delenv("RH_SECRET_KEY", raising=False)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    monkeypatch.setattr(sentinel, "BACKUP_DIR", tmp_path / "backups")
    secretstore.reset_cache()
    owner.reset_rate_limits()
    db.init_db()
    test_client = TestClient(app)
    yield test_client
    secretstore.reset_cache()
    owner.reset_rate_limits()


def _csrf(test_client: TestClient) -> None:
    test_client.headers[CSRF_HEADER] = test_client.cookies.get(auth.CSRF_COOKIE)


def _admin(test_client: TestClient) -> dict:
    res = test_client.post("/api/auth/setup", json={
        "username": "haxno", "password": PASSWORD, "display_name": "Owner"})
    assert res.status_code == 200, res.text
    _csrf(test_client)
    return res.json()["user"]


@pytest.fixture()
def admin(client):
    _admin(client)
    return client


def _researcher(test_client: TestClient, admin_user: dict,
                username: str = "researcher1") -> tuple[TestClient, dict]:
    invite = auth.create_invite(admin_user["id"], 7, "portal test")
    other = TestClient(app)
    res = other.post("/api/auth/register", json={
        "code": invite["code"], "username": username, "password": PASSWORD,
        "display_name": "Researcher"})
    assert res.status_code == 200, res.text
    _csrf(other)
    return other, res.json()["user"]


# ---------------------------------------------------------------- authorisation

def test_owner_page_and_apis_require_owner(client):
    anon = TestClient(app)
    assert anon.get("/admin").status_code == 401
    assert anon.get("/api/admin/owner/overview").status_code == 401
    assert anon.get("/admin/command-center").status_code == 401

    admin_user = _admin(client)
    page = client.get("/admin")
    assert page.status_code == 200
    assert "Owner administration" in page.text
    assert "/static/owner-admin.js?v=" in page.text
    assert page.headers["cache-control"] == "no-cache"

    overview = client.get("/api/admin/owner/overview")
    assert overview.status_code == 200
    assert overview.headers["cache-control"] == "no-store"
    assert overview.json()["users"]["total"] == 1

    researcher, researcher_user = _researcher(client, admin_user)
    assert researcher.get("/admin").status_code == 403
    for path in ("overview", "users", "payments", "platform", "analytics",
                 "storage", "security", "settings"):
        res = researcher.get(f"/api/admin/owner/{path}")
        assert res.status_code == 403, path
    res = researcher.post("/api/admin/owner/storage/integrity")
    assert res.status_code == 403
    assert "owner" in res.text.lower() or "administrator" in res.text.lower()


def test_owner_writes_require_csrf(admin):
    admin.headers[CSRF_HEADER] = ""
    res = admin.post("/api/admin/owner/storage/integrity")
    assert res.status_code == 403
    assert "csrf" in res.text.lower()
    # GET stays available
    assert admin.get("/api/admin/owner/overview").status_code == 200


def test_owner_routes_hidden_from_researcher(client):
    admin_user = _admin(client)
    researcher, _ = _researcher(client, admin_user)
    # The owner portal API namespace must never answer a researcher, even with
    # a valid CSRF token and session.
    for method, path, body in (
            ("get", "/api/admin/owner/notifications", None),
            ("get", "/api/admin/owner/credentials", None),
            ("patch", "/api/admin/owner/settings", {"announcement": "x"}),
            ("post", "/api/admin/owner/storage/backup", None)):
        kwargs = {"json": body} if body is not None else {}
        res = getattr(researcher, method)(path, **kwargs)
        assert res.status_code == 403, (method, path)


# --------------------------------------------------------------------- secrets

def test_credential_vault_encrypts_at_rest_and_never_leaks(admin):
    res = admin.put("/api/admin/owner/credentials/RH_RAZORPAY_KEY_SECRET",
                    json={"value": SECRET_VALUE})
    assert res.status_code == 200, res.text
    body = res.text
    assert SECRET_VALUE not in body
    assert "ciphertext" not in body
    assert "nonce" not in body
    assert "••" in res.json()["credential"]["masked"]

    listing = admin.get("/api/admin/owner/credentials")
    assert listing.status_code == 200
    assert SECRET_VALUE not in listing.text
    item = next(entry for entry in listing.json()["credentials"]
                if entry["name"] == "RH_RAZORPAY_KEY_SECRET")
    assert item["configured"] is True
    assert item["source"] == "vault"
    assert item["masked"] == "••••••••"

    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM admin_secrets WHERE name = ?",
            ("RH_RAZORPAY_KEY_SECRET",)).fetchone()
    finally:
        con.close()
    assert row is not None
    assert row["ciphertext"] and row["nonce"] and row["tag"]
    assert SECRET_VALUE.encode() not in bytes(row["ciphertext"])
    assert SECRET_VALUE.encode() not in bytes(row["tag"])

    # No plaintext anywhere in the database files (main + WAL/SHM if present).
    for file_name in (db.DB_PATH, f"{db.DB_PATH}-wal", f"{db.DB_PATH}-shm"):
        path = Path(file_name)
        if path.exists():
            assert SECRET_VALUE.encode() not in path.read_bytes(), file_name

    value, source = secretstore.get_value("RH_RAZORPAY_KEY_SECRET")
    assert value == SECRET_VALUE
    assert source == "vault"

    # A later credential listing still does not expose it.
    assert SECRET_VALUE not in admin.get("/api/admin/owner/security").text


def test_credential_allowlist_and_validation(admin):
    assert admin.put("/api/admin/owner/credentials/RH_EVIL_KEY",
                     json={"value": "x"}).status_code == 422
    assert admin.put("/api/admin/owner/credentials/RH_RAZORPAY_KEY_ID",
                     json={"value": "   "}).status_code == 422
    assert admin.put("/api/admin/owner/credentials/RH_RAZORPAY_KEY_ID",
                     json={"value": "x" * 600}).status_code == 422
    assert admin.post(
        "/api/admin/owner/credentials/unknown/test").status_code == 422

    stored = admin.put("/api/admin/owner/credentials/RH_RAZORPAY_KEY_ID",
                       json={"value": "rzp_test_public_id"})
    assert stored.status_code == 200
    assert admin.delete(
        "/api/admin/owner/credentials/RH_RAZORPAY_KEY_ID").status_code == 200
    assert admin.delete(
        "/api/admin/owner/credentials/RH_RAZORPAY_KEY_ID").status_code == 404
    assert SECRET_VALUE not in admin.get(
        "/api/admin/owner/credentials").text


def test_vault_rejects_tampered_ciphertext(admin):
    admin.put("/api/admin/owner/credentials/RH_OPENALEX_API_KEY",
              json={"value": "openalex-test-key"})
    con = db.connect()
    try:
        with con:
            con.execute(
                "UPDATE admin_secrets SET ciphertext = ? WHERE name = ?",
                (b"\x00\x01\x02\x03", "RH_OPENALEX_API_KEY"))
    finally:
        con.close()
    with pytest.raises(secretstore.VaultError):
        secretstore.get_value("RH_OPENALEX_API_KEY")


# ------------------------------------------------------------------user control

def test_disable_user_revokes_sessions_and_blocks_login(client):
    admin_user = _admin(client)
    researcher, researcher_user = _researcher(client, admin_user)
    assert researcher.get("/api/auth/me").status_code == 200

    res = client.patch(
        f"/api/admin/owner/users/{researcher_user['id']}/status",
        json={"disabled": True, "reason": "duplicate account"})
    assert res.status_code == 200, res.text
    assert res.json()["user"]["disabled"] is True
    assert res.json()["user"]["disabled_reason"] == "duplicate account"
    assert researcher.get("/api/auth/me").status_code == 401

    login = TestClient(app).post("/api/auth/login", json={
        "username": "researcher1", "password": PASSWORD})
    assert login.status_code == 401
    assert "disabled" in login.json()["detail"].lower()

    # The owner cannot disable themselves, and the final enabled admin is safe.
    me = client.get("/api/auth/me").json()
    assert client.patch(
        f"/api/admin/owner/users/{me['id']}/status",
        json={"disabled": True}).status_code == 422

    enabled = client.patch(
        f"/api/admin/owner/users/{researcher_user['id']}/status",
        json={"disabled": False})
    assert enabled.status_code == 200
    assert enabled.json()["user"]["disabled"] is False
    login = TestClient(app).post("/api/auth/login", json={
        "username": "researcher1", "password": PASSWORD})
    assert login.status_code == 200

    audit = client.get("/api/admin/owner/security").json()["audit"]
    actions = {row["action"] for row in audit}
    assert "owner.user-disabled" in actions
    assert "owner.user-enabled" in actions


def test_role_change_guards_and_audit(client):
    admin_user = _admin(client)
    researcher, researcher_user = _researcher(client, admin_user)

    me = client.get("/api/auth/me").json()
    assert client.patch(
        f"/api/admin/owner/users/{me['id']}/role",
        json={"is_admin": False}).status_code == 422

    res = client.patch(
        f"/api/admin/owner/users/{researcher_user['id']}/role",
        json={"is_admin": True})
    assert res.status_code == 200
    assert res.json()["user"]["is_admin"] is True
    assert len(auth.list_users()) == 2
    assert auth.count_enabled_admins() == 2

    # The promoted account can now open the portal.
    promoted = TestClient(app)
    researcher_login = promoted.post("/api/auth/login", json={
        "username": "researcher1", "password": PASSWORD})
    assert researcher_login.status_code == 200
    _csrf(promoted)
    assert promoted.get("/api/admin/owner/overview").status_code == 200

    res = client.patch(
        f"/api/admin/owner/users/{researcher_user['id']}/role",
        json={"is_admin": False})
    assert res.status_code == 200
    assert auth.count_enabled_admins() == 1

    audit = client.get("/api/admin/owner/security").json()["audit"]
    actions = {row["action"] for row in audit}
    assert "owner.user-role" in actions
    assert "owner.user-role-removed" in actions


def test_password_reset_is_one_time_and_revokes_sessions(client):
    admin_user = _admin(client)
    researcher, researcher_user = _researcher(client, admin_user)

    res = client.post(
        f"/api/admin/owner/users/{researcher_user['id']}/reset-password")
    assert res.status_code == 200
    payload = res.json()
    assert payload["generated"] is True
    temporary = payload["temporary_password"]
    assert temporary
    assert researcher.get("/api/auth/me").status_code == 401

    login = TestClient(app).post("/api/auth/login", json={
        "username": "researcher1", "password": temporary})
    assert login.status_code == 200
    old = TestClient(app).post("/api/auth/login", json={
        "username": "researcher1", "password": PASSWORD})
    assert old.status_code == 401

    audit = client.get("/api/admin/owner/security").json()["audit"]
    assert "owner.user-password-reset" in {row["action"] for row in audit}


def test_invite_create_and_revoke(client):
    _admin(client)
    res = client.post("/api/admin/owner/invites",
                      json={"days": 5, "note": "collaborator"})
    assert res.status_code == 200
    code = res.json()["invite"]["code"]
    assert code.startswith("hx_")
    invite_id = res.json()["invite"]["id"]

    listing = client.get("/api/admin/owner/invites").json()
    listed = next(item for item in listing["invites"] if item["id"] == invite_id)
    assert listed["state"] == "active"
    assert "code" not in listed  # only the hash is stored

    assert client.delete(
        f"/api/admin/owner/invites/{invite_id}").status_code == 200
    listing = client.get("/api/admin/owner/invites").json()
    listed = next(item for item in listing["invites"] if item["id"] == invite_id)
    assert listed["state"] == "revoked"
    assert client.delete(
        f"/api/admin/owner/invites/{invite_id}").status_code == 404
    assert client.post("/api/admin/owner/invites",
                       json={"days": 0}).status_code == 422


# -------------------------------------------------------------------- settings

def test_session_ttl_setting_changes_new_sessions(client):
    admin_user = _admin(client)
    _, researcher_user = _researcher(client, admin_user)

    res = client.patch("/api/admin/owner/settings",
                       json={"session_ttl_days": 2})
    assert res.status_code == 200
    assert res.json()["settings"]["values"]["session_ttl_days"] == "2"
    assert auth.session_ttl_days() == 2

    assert client.patch("/api/admin/owner/settings",
                        json={"session_ttl_days": 0}).status_code == 422
    assert client.patch("/api/admin/owner/settings",
                        json={"session_ttl_days": 31}).status_code == 422

    login = TestClient(app).post("/api/auth/login", json={
        "username": "researcher1", "password": PASSWORD})
    assert login.status_code == 200
    con = db.connect()
    try:
        row = con.execute(
            "SELECT created_at, expires_at FROM sessions "
            "WHERE user_id = ? ORDER BY rowid DESC LIMIT 1",
            (researcher_user["id"],)).fetchone()
    finally:
        con.close()
    created = datetime.fromisoformat(row["created_at"])
    expires = datetime.fromisoformat(row["expires_at"])
    assert 1.9 <= (expires - created).total_seconds() / 86400 <= 2.1


def test_announcement_and_maintenance_effects(client):
    admin_user = _admin(client)
    researcher, _ = _researcher(client, admin_user)
    assert researcher.get("/api/papers").status_code == 200

    res = client.patch("/api/admin/owner/settings", json={
        "announcement": "Scheduled maintenance at 18:00 UTC."})
    assert res.status_code == 200
    state = researcher.get("/api/auth/state").json()
    assert state["announcement"] == "Scheduled maintenance at 18:00 UTC."
    assert state["maintenance"] is False

    assert client.patch("/api/admin/owner/settings",
                        json={"announcement": "x" * 281}).status_code == 422

    res = client.patch("/api/admin/owner/settings",
                       json={"maintenance_mode": True})
    assert res.status_code == 200
    blocked = researcher.get("/api/papers")
    assert blocked.status_code == 503
    assert "maintenance" in blocked.json()["detail"].lower()
    assert researcher.get("/api/auth/state").json()["maintenance"] is True
    # The owner portal and owner APIs stay reachable.
    assert client.get("/api/admin/owner/overview").status_code == 200
    assert client.get("/api/papers").status_code == 200

    assert client.patch("/api/admin/owner/settings",
                        json={"maintenance_mode": False}).status_code == 200
    assert researcher.get("/api/papers").status_code == 200
    assert researcher.get("/api/auth/state").json()["maintenance"] is False

    audit = client.get("/api/admin/owner/security").json()["audit"]
    assert "owner.settings-updated" in {row["action"] for row in audit}


# --------------------------------------------------------------------- storage

def test_backup_integrity_and_storage_payload(admin):
    res = admin.post("/api/admin/owner/storage/backup")
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["name"].startswith("research_hub_")
    backup_path = Path(sentinel.BACKUP_DIR) / payload["name"]
    assert backup_path.exists()
    assert payload["bytes"] > 0

    storage_payload = admin.get("/api/admin/owner/storage").json()
    assert storage_payload["backups"]["exists"] is True
    assert storage_payload["backups"]["ok"] is True
    names = [item["name"] for item in storage_payload["backups"]["items"]]
    assert payload["name"] in names
    assert str(Path(db.DB_PATH).parent) not in json.dumps(storage_payload)

    integrity = admin.post("/api/admin/owner/storage/integrity")
    assert integrity.status_code == 200
    assert integrity.json()["quick_check"]["ok"] is True
    assert integrity.json()["foreign_keys"]["ok"] is True

    audit = admin.get("/api/admin/owner/security").json()["audit"]
    actions = {row["action"] for row in audit}
    assert "owner.backup-created" in actions
    assert "owner.integrity-check" in actions


# --------------------------------------------------------------- notifications

def test_notifications_are_derived_and_read_state_is_per_owner(client):
    admin_user = _admin(client)
    data = client.get("/api/admin/owner/notifications").json()
    alert_ids = {alert["id"] for alert in data["alerts"]}
    assert "backup-missing" in alert_ids
    assert data["unread"] >= 1

    res = client.post("/api/admin/owner/notifications/read",
                      json={"ids": ["backup-missing"]})
    assert res.status_code == 200
    read_alert = next(alert for alert in res.json()["alerts"]
                      if alert["id"] == "backup-missing")
    assert read_alert["read"] is True

    data = client.get("/api/admin/owner/notifications").json()
    assert next(alert for alert in data["alerts"]
                if alert["id"] == "backup-missing")["read"] is True

    # A real backup clears the condition entirely.
    assert client.post("/api/admin/owner/storage/backup").status_code == 200
    data = client.get("/api/admin/owner/notifications").json()
    assert "backup-missing" not in {alert["id"] for alert in data["alerts"]}

    all_read = client.post("/api/admin/owner/notifications/read", json={})
    assert all_read.status_code == 200
    assert all_read.json()["unread"] == 0
    assert admin_user["id"]


def test_notifications_read_state_isolated_between_owners(client):
    admin_user = _admin(client)
    client.post("/api/admin/owner/notifications/read", json={})
    second = _admin_second(client, admin_user)
    data = second.get("/api/admin/owner/notifications").json()
    assert data["unread"] >= 1


def _admin_second(test_client: TestClient, first_admin: dict) -> TestClient:
    """Promote a second owner and return its signed-in client."""
    invite = auth.create_invite(first_admin["id"], 7, "second owner")
    other = TestClient(app)
    res = other.post("/api/auth/register", json={
        "code": invite["code"], "username": "secondowner", "password": PASSWORD,
        "display_name": "Second Owner"})
    assert res.status_code == 200
    auth.set_admin(res.json()["user"]["id"], True)
    _csrf(other)
    return other


# ---------------------------------------------------------------- rate limits

def test_owner_actions_are_rate_limited(admin):
    statuses = []
    for _ in range(6):
        statuses.append(admin.post(
            "/api/admin/owner/storage/integrity").status_code)
    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429
    res = admin.post("/api/admin/owner/storage/integrity")
    assert res.status_code == 429
    assert "retry-after" in {key.lower() for key in res.headers.keys()}


# ------------------------------------------------------------------- privacy

def test_owner_portals_never_expose_manuscript_content(client):
    admin_user = _admin(client)
    researcher, _ = _researcher(client, admin_user)
    unique_title = "Private wing aeroelasticity manuscript 9f3c"
    res = researcher.post("/api/papers", json={
        "title": unique_title, "authors": "T. Tester",
        "abstract": "Unpublished private abstract text."})
    assert res.status_code == 200

    for path in ("overview", "platform", "analytics", "storage", "security",
                 "payments", "settings"):
        text = client.get(f"/api/admin/owner/{path}").text
        assert unique_title not in text, path
        assert "Unpublished private abstract text" not in text, path

    overview = client.get("/api/admin/owner/overview").json()
    assert overview["research"]["papers"] == 1
    assert overview["research"]["papers_by_status"]


def test_analytics_counts_rows_recorded_today(client):
    """The daily series must use date keys, not string keys that never match."""
    admin_user = _admin(client)
    researcher, _ = _researcher(client, admin_user)
    res = researcher.post("/api/papers", json={"title": "Analytics fixture"})
    assert res.status_code == 200

    data = client.get("/api/admin/owner/analytics?days=7").json()
    assert data["days"] == 7
    assert data["totals"]["signups"] >= 2
    assert data["totals"]["papers"] == 1
    assert data["unavailable"] == []
    today = datetime.now(timezone.utc).date().isoformat()
    row = next(item for item in data["series"] if item["date"] == today)
    assert row["signups"] >= 2
    assert row["papers"] == 1
