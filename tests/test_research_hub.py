"""Research Hub tests: storage layer + API.

Covers the Phase 2 guarantees as well: first-run setup, session auth,
document upload validation, versioning, and the no-fake-content rules
(demo data is flagged; status history is always recorded with the
authenticated actor).
"""
import base64

import pytest
from fastapi.testclient import TestClient

from research_hub import db, storage
from research_hub.app import app

PASSWORD = "correct horse battery"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    return TestClient(app)


@pytest.fixture()
def authed(client):
    res = client.post("/api/auth/setup", json={
        "username": "haxno", "password": PASSWORD, "display_name": "Dr. Local"})
    assert res.status_code == 200
    return client


def _setup_user(client, username="haxno"):
    res = client.post("/api/auth/setup", json={
        "username": username, "password": PASSWORD, "display_name": "Dr. Local"})
    assert res.status_code == 200
    return res.json()["user"]


def _create(client, **overrides):
    payload = {"title": "A test paper on wing aeroelasticity", "authors": "T. Tester"}
    payload.update(overrides)
    res = client.post("/api/papers", json=payload)
    assert res.status_code == 200
    return res.json()


def _upload(client, name="manuscript.pdf", content=b"%PDF-1.4 test file", **overrides):
    body = {"filename": name, "content_b64": base64.b64encode(content).decode()}
    body.update(overrides)
    res = client.post("/api/documents", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def _version(client, doc_id, name="manuscript.pdf", content=b"%PDF-1.4 v2", note=""):
    res = client.post(f"/api/documents/{doc_id}/versions", json={
        "filename": name, "content_b64": base64.b64encode(content).decode(),
        "note": note})
    assert res.status_code == 200, res.text
    return res.json()


# ---------------- authentication (Phase 2) ----------------

def test_first_run_setup_and_state(client):
    state = client.get("/api/auth/state").json()
    assert state["setup_required"] is True
    assert state["authenticated"] is False
    # weak password rejected
    assert client.post("/api/auth/setup",
                       json={"username": "haxno", "password": "short"}).status_code == 422
    user = _setup_user(client)
    assert user["username"] == "haxno"
    assert "password_hash" not in user          # hash never leaves the server
    state = client.get("/api/auth/state").json()
    assert state["authenticated"] is True
    # setup cannot run twice
    res = client.post("/api/auth/setup",
                      json={"username": "other", "password": "another-pass-1"})
    assert res.status_code == 409
    # the session cookie now unlocks the API
    assert client.get("/api/papers").status_code == 200


def test_api_requires_authentication(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    anon = TestClient(app)
    assert anon.get("/api/papers").status_code == 401
    assert anon.get("/api/documents").status_code == 401
    assert anon.post("/api/demo/load").status_code == 401
    assert anon.get("/api/auth/state").json()["setup_required"] is True


def test_login_logout_flow(client):
    _setup_user(client)
    res = client.post("/api/auth/login",
                      json={"username": "haxno", "password": "wrong-pass"})
    assert res.status_code == 401
    res = client.post("/api/auth/login",
                      json={"username": "haxno", "password": PASSWORD})
    assert res.status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_change_password_revokes_other_sessions(client):
    _setup_user(client)
    other = TestClient(app)   # a second session on the same install
    assert other.post("/api/auth/login",
                      json={"username": "haxno", "password": PASSWORD}).status_code == 200
    res = client.post("/api/auth/change-password", json={
        "current_password": PASSWORD, "new_password": "fresh-password-9"})
    assert res.status_code == 200
    assert other.get("/api/auth/me").status_code == 401       # other session revoked
    assert client.get("/api/auth/me").status_code == 200      # current session kept
    assert client.post("/api/auth/login",
                       json={"username": "haxno", "password": PASSWORD}).status_code == 401


def test_profile_update(client):
    _setup_user(client)
    res = client.patch("/api/auth/me",
                       json={"display_name": "Dr. T. Est", "orcid": "0000-0002-1825-0097"})
    assert res.status_code == 200
    me = client.get("/api/auth/me").json()
    assert me["display_name"] == "Dr. T. Est"
    assert me["orcid"] == "0000-0002-1825-0097"


# ---------------- papers ----------------

def test_create_and_read_paper(authed):
    paper = _create(authed)
    assert paper["status"] == "idea"
    fetched = authed.get(f"/api/papers/{paper['id']}").json()
    assert fetched["title"] == paper["title"]
    types = [e["event_type"] for e in fetched["events"]]
    assert types == ["created"]
    assert fetched["events"][0]["actor"] == "haxno"   # authenticated actor recorded
    assert fetched["events"][0]["created_at"]         # timestamp recorded


def test_title_required(authed):
    res = authed.post("/api/papers", json={"title": "   "})
    assert res.status_code == 422


def test_status_change_records_full_history(authed):
    paper = _create(authed)
    res = authed.post(f"/api/papers/{paper['id']}/status",
                      json={"status": "submitted", "note": "via EM portal"})
    assert res.status_code == 200
    events = authed.get(f"/api/papers/{paper['id']}").json()["events"]
    change = next(e for e in events if e["event_type"] == "status_change")
    assert change["from_status"] == "idea"
    assert change["to_status"] == "submitted"
    assert change["note"] == "via EM portal"
    assert change["actor"] == "haxno"
    dup = authed.post(f"/api/papers/{paper['id']}/status", json={"status": "submitted"})
    assert dup.status_code == 422   # same-status change rejected


def test_invalid_status_rejected(authed):
    paper = _create(authed)
    res = authed.post(f"/api/papers/{paper['id']}/status", json={"status": "nonsense"})
    assert res.status_code == 422


def test_update_details_records_event_and_blocks_status_field(authed):
    paper = _create(authed)
    res = authed.patch(f"/api/papers/{paper['id']}",
                       json={"title": "Renamed", "status": "published"})
    assert res.status_code == 200
    fetched = res.json()
    assert fetched["title"] == "Renamed"
    assert fetched["status"] == "idea"  # status can only change via /status endpoint
    updates = [e for e in fetched["events"] if e["event_type"] == "update"]
    assert updates and "title" in updates[0]["note"]


def test_summary_buckets_and_activity(authed):
    _create(authed)
    _create(authed, title="Second paper")
    authed.post("/api/papers", json={"title": "Third", "status": "published"})
    s = authed.get("/api/summary").json()
    assert s["total_papers"] == 3
    assert s["buckets"]["preparing"] == 2
    assert s["buckets"]["published"] == 1
    assert s["recent_activity"]


def test_papers_filter_and_search(authed):
    _create(authed)
    _create(authed, title="Journal-format study", authors="X. Y", doi="10.1/x")
    assert len(authed.get("/api/papers?q=journal").json()) == 1
    assert authed.get("/api/papers?status=published").json() == []


def test_delete_paper(authed):
    paper = _create(authed)
    assert authed.delete(f"/api/papers/{paper['id']}").json()["deleted"] is True
    assert authed.get(f"/api/papers/{paper['id']}").status_code == 404
    assert authed.get("/api/papers").json() == []


def test_demo_data_is_flagged_and_isolated(authed):
    paper = _create(authed)  # a real record
    loaded = authed.post("/api/demo/load").json()["loaded"]
    assert loaded == len(db._demo_rows())
    papers = authed.get("/api/papers").json()
    demo = [p for p in papers if p["is_demo"]]
    assert len(demo) == loaded
    assert all(p["title"].startswith("DEMO") for p in demo)
    assert authed.get("/api/summary").json()["has_demo"] is True
    cleared = authed.post("/api/demo/clear").json()["cleared"]
    assert cleared == loaded
    remaining = authed.get("/api/papers").json()
    assert [p["id"] for p in remaining] == [paper["id"]]


def test_demo_status_deadlines_appear_in_summary(authed):
    authed.post("/api/demo/load")
    s = authed.get("/api/summary").json()
    assert any(d["revision_deadline"] for d in s["upcoming_deadlines"])


# ---------------- document library (Phase 2) ----------------

def test_document_upload_and_listing(authed):
    _upload(authed, title="ML survey", folder="Reviews", tags="ml, survey",
            doc_type="reference")
    _upload(authed, name="notes.txt", content=b"# scratch notes",
            title="Scratch notes", folder="Scratch", tags="idea", doc_type="notes")
    docs = authed.get("/api/documents").json()
    assert len(docs) == 2
    assert {d["doc_type"] for d in docs} == {"reference", "notes"}
    assert len(authed.get("/api/documents?q=ml").json()) == 1
    assert len(authed.get("/api/documents?folder=Reviews").json()) == 1
    assert len(authed.get("/api/documents?doc_type=notes").json()) == 1
    assert len(authed.get("/api/documents?tag=ml").json()) == 1
    facets = authed.get("/api/documents/facets").json()
    assert facets["folders"] == ["Reviews", "Scratch"]
    assert facets["tags"] == ["idea", "ml", "survey"]


def test_upload_validation_rules(authed, monkeypatch):
    # disallowed extension
    res = authed.post("/api/documents", json={
        "filename": "evil.exe",
        "content_b64": base64.b64encode(b"MZ").decode()})
    assert res.status_code == 422
    # fake PDF — magic-byte sniffing rejects renamed files
    res = authed.post("/api/documents", json={
        "filename": "fake.pdf",
        "content_b64": base64.b64encode(b"hello world").decode()})
    assert res.status_code == 422
    # invalid base64 payload
    res = authed.post("/api/documents",
                      json={"filename": "a.pdf", "content_b64": "!!not-b64!!"})
    assert res.status_code == 422
    # unknown document type
    res = authed.post("/api/documents", json={
        "filename": "m.pdf", "content_b64": base64.b64encode(b"%PDF-1.4").decode(),
        "doc_type": "mystery"})
    assert res.status_code == 422
    # link to a nonexistent paper
    res = authed.post("/api/documents", json={
        "filename": "m.pdf", "content_b64": base64.b64encode(b"%PDF-1.4").decode(),
        "paper_id": "nope123"})
    assert res.status_code == 422
    # oversize file
    monkeypatch.setattr(storage, "MAX_UPLOAD_BYTES", 64)
    res = authed.post("/api/documents", json={
        "filename": "big.pdf",
        "content_b64": base64.b64encode(b"%PDF-1.4" + b"x" * 100).decode()})
    assert res.status_code == 422
    assert authed.get("/api/documents").json() == []   # nothing was stored


def test_duplicate_upload_rejected(authed):
    content = b"%PDF-1.4 identical bytes"
    _upload(authed, content=content, title="Original")
    res = authed.post("/api/documents", json={
        "filename": "other.pdf",
        "content_b64": base64.b64encode(content).decode()})
    assert res.status_code == 409
    assert len(authed.get("/api/documents").json()) == 1


def test_document_versioning_and_download(authed):
    v1 = b"%PDF-1.4 first draft"
    doc = _upload(authed, content=v1, title="Thesis chapter")
    v2 = _version(authed, doc["id"], content=b"%PDF-1.4 revised after feedback",
                  note="addressed reviewer comments")
    assert v2["version"] == 2
    detail = authed.get(f"/api/documents/{doc['id']}").json()
    assert len(detail["versions"]) == 2
    assert detail["versions"][0]["version"] == 2       # newest first
    assert detail["versions"][0]["note"] == "addressed reviewer comments"
    assert "storage_name" not in detail["versions"][0]  # internal detail not exposed
    # identical new version rejected
    res = authed.post(f"/api/documents/{doc['id']}/versions", json={
        "filename": "m.pdf",
        "content_b64": base64.b64encode(b"%PDF-1.4 revised after feedback").decode()})
    assert res.status_code == 422
    # downloads: specific version and current
    r1 = authed.get(f"/api/documents/{doc['id']}/download?version=1")
    assert r1.status_code == 200
    assert r1.content == v1
    current = authed.get(f"/api/documents/{doc['id']}/download")
    assert current.content == b"%PDF-1.4 revised after feedback"
    assert "manuscript.pdf" in current.headers.get("content-disposition", "")


def test_document_download_requires_auth(client):
    _setup_user(client)
    doc = _upload(client)
    anon = TestClient(app)
    assert anon.get(f"/api/documents/{doc['id']}/download").status_code == 401


def test_delete_document_removes_files(authed):
    doc = _upload(authed, content=b"%PDF-1.4 v1")
    _version(authed, doc["id"], content=b"%PDF-1.4 v2")
    assert len(list(storage.DOCS_DIR.iterdir())) == 2
    assert authed.delete(f"/api/documents/{doc['id']}").json()["deleted"] is True
    assert authed.get(f"/api/documents/{doc['id']}").status_code == 404
    assert list(storage.DOCS_DIR.iterdir()) == []      # files really removed


def test_paper_delete_clears_document_link(authed):
    paper = _create(authed)
    doc = _upload(authed, paper_id=paper["id"])
    assert doc["paper_title"] == paper["title"]
    assert authed.delete(f"/api/papers/{paper['id']}").json()["deleted"] is True
    doc2 = authed.get(f"/api/documents/{doc['id']}").json()
    assert doc2["paper_id"] == ""
    assert not doc2["paper_title"]
