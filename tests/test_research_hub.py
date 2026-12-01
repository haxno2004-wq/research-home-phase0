"""Research Hub tests: storage layer + API.

Covers the Phase 2 guarantees as well: first-run setup, session auth,
document upload validation, versioning, and the no-fake-content rules
(demo data is flagged; status history is always recorded with the
authenticated actor).

Phase 3 coverage: verified external sources (Crossref / OpenAlex / DOAJ)
are exercised through monkeypatched adapters — tests never touch the
network — and every failure mode is honest ("unavailable"/"not found"),
never a fabricated value.
"""
import base64
import io
import json
import zipfile
from datetime import date, timedelta
from xml.sax.saxutils import escape

import pytest
from fastapi.testclient import TestClient

from research_hub import (auth, db, extract, homefeed, literature, storage,
                          textproc, writing)
from research_hub import similarity as simlib
from research_hub.app import app
from research_hub.sources import base as source_base
from research_hub.sources import crossref, doaj, openalex

PASSWORD = "correct horse battery"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    return TestClient(app)


def _csrf(client):
    """Carry the double-submit token on state-changing test requests."""
    client.headers["X-CSRF-Token"] = client.cookies.get("rh_csrf")


@pytest.fixture()
def authed(client):
    res = client.post("/api/auth/setup", json={
        "username": "haxno", "password": PASSWORD, "display_name": "Dr. Local"})
    assert res.status_code == 200
    _csrf(client)
    return client


def _setup_user(client, username="haxno"):
    res = client.post("/api/auth/setup", json={
        "username": username, "password": PASSWORD, "display_name": "Dr. Local"})
    assert res.status_code == 200
    _csrf(client)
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
    _csrf(other)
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


# ---------------- verified external sources (Phase 3, no network) ----------------

CROSSREF_WORK = {
    "doi": "10.1000/fake.2026", "title": "A verified work about wing flutter",
    "authors": "T. Tester, D. Check", "year": 2021, "venue": "Journal of Tests",
    "type": "journal-article", "publisher": "Honest Publishers",
    "issn": "1111-2222, 3333-4444", "url": "https://doi.org/10.1000/fake.2026",
    "citations_crossref": 12, "references_count": 40,
}
OPENALEX_WORK = {
    "oa_id": "https://openalex.org/W9999", "doi": "10.1000/fake.2026",
    "title": "A verified work about wing flutter", "authors": "T. Tester, D. Check",
    "year": 2021, "venue": "Journal of Tests", "source_issn": "1111-2222",
    "source_is_in_doaj": False, "type": "journal-article",
    "citations_openalex": 14, "open_access": True, "oa_url": "https://example.org/oa",
    "referenced_works": ["https://openalex.org/W1", "https://openalex.org/W2"],
}
REFERENCE_ROWS = [
    {"position": 1, "title": "A real indexed reference", "authors": "A. Author",
     "year": 2017, "doi": "10.1000/ref.1", "venue": "Ref Journal",
     "oa_id": "https://openalex.org/W1"},
    {"position": 2, "title": "Not indexed in OpenAlex", "authors": "",
     "year": None, "doi": "", "venue": "", "oa_id": ""},
]
DOAJ_JOURNAL = {"in_doaj": True, "title": "Journal of Tests",
                "publisher": "Honest Publishers", "license": "CC BY",
                "apc": False, "url": "https://doaj.org/toc/jot"}
CITING_WORKS = {
    "results": [
        {"oa_id": "https://openalex.org/W3", "doi": "10.1000/cite.1",
         "title": "A later work citing the seed", "authors": "C. Citer",
         "year": 2023, "venue": "Citing Journal", "external_id":
         "https://openalex.org/W3"},
        {"oa_id": "https://openalex.org/W4", "doi": "",
         "title": "Another work citing the seed", "authors": "D. Later",
         "year": 2024, "venue": "", "external_id": "https://openalex.org/W4"},
    ],
    "total": 42,
}


@pytest.fixture()
def mock_sources(monkeypatch):
    """Replace every adapter call with deterministic fixtures (no network)."""
    monkeypatch.setattr(crossref, "fetch_work_by_doi", lambda doi: dict(CROSSREF_WORK))
    monkeypatch.setattr(openalex, "fetch_work_by_doi", lambda doi: dict(OPENALEX_WORK))
    monkeypatch.setattr(openalex, "fetch_referenced_works", lambda ids, limit=25:
                        [dict(r) for r in REFERENCE_ROWS])
    monkeypatch.setattr(doaj, "journal_by_issn", lambda issn: dict(DOAJ_JOURNAL))


def test_clean_doi_strips_known_prefixes():
    assert source_base.clean_doi(" https://doi.org/10.1000/abc ") == "10.1000/abc"
    assert source_base.clean_doi("doi:10.1000/abc") == "10.1000/abc"
    assert source_base.clean_doi("DOI:10.1000/abc") == "10.1000/abc"
    assert source_base.clean_doi("10.1000/abc") == "10.1000/abc"
    assert source_base.clean_doi("") == ""


def test_verify_stores_sources_with_retrieval_date(authed, mock_sources):
    paper = _create(authed, doi="https://doi.org/10.1000/fake.2026")
    res = authed.post(f"/api/papers/{paper['id']}/verify")
    assert res.status_code == 200, res.text
    r = res.json()
    assert r["doi"] == "10.1000/fake.2026"          # prefix stripped before calling
    assert r["crossref"]["status"] == "ok"
    assert r["openalex"]["status"] == "ok"
    assert r["doaj"]["status"] == "ok"
    assert r["references"]["status"] == "ok"
    assert r["references"]["count"] == 2
    assert r["retrieved_at"]                          # recorded for provenance

    p = authed.get(f"/api/papers/{paper['id']}").json()
    by_source = {s["source"]: s for s in p["sources"]}
    assert set(by_source) == {"crossref", "openalex", "doaj"}
    assert by_source["crossref"]["data"]["citations_crossref"] == 12
    assert by_source["crossref"]["doi"] == "10.1000/fake.2026"
    assert by_source["crossref"]["retrieved_at"]
    assert by_source["doaj"]["data"]["in_doaj"] is True

    refs = authed.get(f"/api/papers/{paper['id']}/references").json()["references"]
    assert [x["position"] for x in refs] == [1, 2]
    assert refs[0]["title"] == "A real indexed reference"
    assert refs[1]["title"] == "Not indexed in OpenAlex"
    assert refs[1]["doi"] == ""
    assert all(x["source"] == "openalex" and x["retrieved_at"] for x in refs)


def test_verify_without_doi_is_rejected(authed, mock_sources):
    paper = _create(authed)
    res = authed.post(f"/api/papers/{paper['id']}/verify")
    assert res.status_code == 422
    assert "DOI" in res.json()["detail"]


def test_verify_reports_failures_honestly_never_fabricates(authed, monkeypatch):
    paper = _create(authed, doi="10.1000/fake.2026")

    def boom(doi):
        raise source_base.SourceError("provider returned HTTP 503")

    monkeypatch.setattr(crossref, "fetch_work_by_doi", boom)
    monkeypatch.setattr(openalex, "fetch_work_by_doi", lambda doi: None)
    monkeypatch.setattr(openalex, "fetch_referenced_works",
                        lambda ids, limit=25: pytest.fail("must not be called"))
    monkeypatch.setattr(doaj, "journal_by_issn",
                        lambda issn: pytest.fail("must not be called"))
    r = authed.post(f"/api/papers/{paper['id']}/verify").json()
    assert r["crossref"] == {"status": "unavailable",
                             "error": "provider returned HTTP 503"}
    assert r["openalex"] == {"status": "not_found"}
    assert r["references"] == {"status": "skipped", "count": 0}
    assert "doaj" not in r                              # no ISSN → not called
    assert r["retrieved_at"] is None

    # nothing fabricated: no source rows exist for the failed lookups
    p = authed.get(f"/api/papers/{paper['id']}").json()
    assert p["sources"] == []
    assert authed.get(f"/api/papers/{paper['id']}/references").json()["references"] == []


def test_reverify_replaces_previous_data(authed, mock_sources):
    paper = _create(authed, doi="10.1000/fake.2026")
    authed.post(f"/api/papers/{paper['id']}/verify")
    authed.post(f"/api/papers/{paper['id']}/verify")
    p = authed.get(f"/api/papers/{paper['id']}").json()
    assert len([s for s in p["sources"] if s["source"] == "crossref"]) == 1
    refs = authed.get(f"/api/papers/{paper['id']}/references").json()["references"]
    assert len(refs) == 2


def test_network_builds_typed_edges_and_uses_cache(authed, mock_sources,
                                                   monkeypatch):
    calls = {"n": 0}

    def citing(oa_id, limit=25):
        calls["n"] += 1
        assert oa_id.endswith("W9999")
        return dict(CITING_WORKS)

    monkeypatch.setattr(openalex, "fetch_citing_works", citing)
    paper = _create(authed, doi="10.1000/fake.2026")
    authed.post(f"/api/papers/{paper['id']}/verify")

    res = authed.get(f"/api/papers/{paper['id']}/network")
    assert res.status_code == 200, res.text
    r = res.json()
    assert r["status"] == "ok"
    assert r["errors"] == {}
    assert r["seed"]["oa_id"] == "https://openalex.org/W9999"
    assert r["seed"]["source"] == "local record + OpenAlex"
    assert r["counts"] == {
        "references": 2, "references_linked": 1,
        "citing": 2, "citing_total": 42,
        "nodes": 4, "edges": 3,
    }
    assert {e["type"] for e in r["edges"]} == {"cites", "cited"}
    assert all(e["source"] == "openalex" and e["retrieved_at"]
               for e in r["edges"])
    assert all(e["label"] for e in r["edges"])
    assert r["cached"]["citing"] is False
    assert r["sections"]["citing"]["cached"] is False
    assert r["sections"]["references"]["retrieved_at"]
    assert r["sections"]["citing"]["retrieved_at"]
    assert r["retrieved_at"]

    by_node = {n["id"]: n for n in r["nodes"]}
    assert by_node["seed"]["degree"] == 3
    assert by_node["https://openalex.org/W1"]["kind"] == "reference"
    assert by_node["https://openalex.org/W3"]["kind"] == "citing"
    assert by_node["https://openalex.org/W3"]["degree"] == 1
    assert r["references"][1]["linked"] is False
    assert r["references"][1]["node_id"] == ""
    assert any("Shared keywords are never drawn as citations." in n
               for n in r["notes"])

    second = authed.get(f"/api/papers/{paper['id']}/network").json()
    assert calls["n"] == 1                    # second call is a cache hit
    assert second["cached"]["citing"] is True
    assert second["counts"]["edges"] == 3


def test_network_reports_citing_failure_without_losing_references(
        authed, mock_sources, monkeypatch):
    paper = _create(authed, doi="10.1000/fake.2026")
    authed.post(f"/api/papers/{paper['id']}/verify")

    def boom(oa_id, limit=25):
        raise source_base.SourceError("rate limited by the provider (HTTP 429)")

    monkeypatch.setattr(openalex, "fetch_citing_works", boom)
    r = authed.get(f"/api/papers/{paper['id']}/network").json()
    assert r["status"] == "partial"
    assert "rate limited" in r["errors"]["citing"]
    assert r["sections"]["citing"]["status"] == "unavailable"
    assert r["counts"]["references"] == 2
    assert r["counts"]["references_linked"] == 1
    assert r["counts"]["citing"] == 0
    assert {e["type"] for e in r["edges"]} == {"cited"}
    assert any(n["kind"] == "reference" for n in r["nodes"])


def test_network_without_openalex_record_is_honest(authed, monkeypatch):
    paper = _create(authed)
    monkeypatch.setattr(
        openalex, "fetch_citing_works",
        lambda *a, **k: pytest.fail("must not call OpenAlex without an ID"))
    r = authed.get(f"/api/papers/{paper['id']}/network").json()
    assert r["status"] == "unavailable"
    assert "OpenAlex" in r["errors"]["citing"]
    assert "reference" in r["errors"]["references"].lower()
    assert r["counts"] == {
        "references": 0, "references_linked": 0,
        "citing": 0, "citing_total": None,
        "nodes": 1, "edges": 0,
    }
    assert [n["id"] for n in r["nodes"]] == ["seed"]
    assert r["references"] == [] and r["citing"] == []


def test_network_quota_error_is_reported(authed, mock_sources, monkeypatch):
    paper = _create(authed, doi="10.1000/fake.2026")
    authed.post(f"/api/papers/{paper['id']}/verify")

    def no_quota(*args, **kwargs):
        raise literature.QuotaExceeded(
            "Daily openalex search limit (30) reached. Cached results are "
            "still served; try again tomorrow.")

    monkeypatch.setattr(literature, "consume_quota", no_quota)
    monkeypatch.setattr(
        openalex, "fetch_citing_works",
        lambda *a, **k: pytest.fail("must not fetch when quota is spent"))
    r = authed.get(f"/api/papers/{paper['id']}/network").json()
    assert r["status"] == "partial"
    assert "Daily openalex search limit" in r["errors"]["citing"]
    assert r["counts"]["citing"] == 0
    assert r["counts"]["references"] == 2


def test_paper_abstract_and_keywords_roundtrip(authed):
    paper = _create(authed, abstract="Flutter suppression via plasma actuators.",
                    keywords="aeroelasticity, plasma")
    assert paper["abstract"].startswith("Flutter suppression")
    assert paper["keywords"] == "aeroelasticity, plasma"
    res = authed.patch(f"/api/papers/{paper['id']}",
                       json={"abstract": "Updated.", "keywords": "one, two, three"})
    assert res.status_code == 200
    got = authed.get(f"/api/papers/{paper['id']}").json()
    assert got["abstract"] == "Updated."
    assert got["keywords"] == "one, two, three"


def test_portfolio_aggregates_verified_data(authed, mock_sources):
    real = _create(authed, title="The verified flutter paper",
                   doi="10.1000/fake.2026", status="published")
    _create(authed, title="Unverified draft paper")

    # before verification the citation total is None — shown as unavailable
    before = authed.get("/api/portfolio").json()
    assert before["verified"]["papers_verified"] == 0
    assert before["verified"]["citations_total"] is None

    assert authed.post(f"/api/papers/{real['id']}/verify").status_code == 200

    pf = authed.get("/api/portfolio").json()
    assert pf["user"]["username"] == "haxno"
    assert pf["stats"]["total"] == 2
    assert pf["stats"]["published"] == 1
    assert pf["verified"]["papers_with_doi"] == 1
    assert pf["verified"]["papers_verified"] == 1
    assert pf["verified"]["citations_total"] == 12      # from Crossref only
    assert len(pf["papers"]) == 2
    assert any(x["title"] == "The verified flutter paper" for x in pf["papers"])
    assert any(x["title"] == "Unverified draft paper" for x in pf["papers"])
    assert pf["documents"] == {"count": 0, "size_bytes": 0}


def test_portfolio_citation_sum_skips_unnumeric_counts(authed):
    paper = _create(authed, doi="10.1000/fake.2026")
    db.record_source(paper["id"], "crossref", "10.1000/x",
                     {"citations_crossref": "not-a-number"})
    assert db.verified_citation_sum() is None    # non-numeric counts contribute 0
    db.record_source(paper["id"], "openalex", "10.1000/x", {"citations_openalex": 7})
    assert db.verified_citation_sum() is None    # openalex rows are not summed
    # a later numeric crossref row replaces the earlier one for that source
    db.record_source(paper["id"], "crossref", "10.1000/x", {"citations_crossref": 5})
    assert db.verified_citation_sum() == 5


# ---------------- journal recommendation engine (Phase 3 part 2, no network) ----------------

DOAJ_JOURNAL_SEARCH = [
    {"in_doaj": True, "doaj_id": "d1",
     "title": "Journal of Machine Learning Research", "publisher": "JMLR",
     "license": "CC BY", "apc": False, "issn": "1533-7928",
     "eissn": "1533-7928", "keywords": ["machine learning", "statistics"],
     "subjects": ["Machine learning"],
     "review_process": "Single anonymous peer review",
     "aims_scope_url": "", "homepage_url": "", "publication_time_weeks": 10,
     "url": "https://doaj.org/toc/1533-7928"},
]
OPENALEX_SOURCES = [
    {"oa_id": "https://openalex.org/S111", "title": "Journal of Machine Learning Research",
     "issn": "1533-7928", "homepage": "", "publisher": "MIT Press",
     "works_count": 5000, "cited_by_count": 300000, "h_index": 200,
     "mean_citedness_2yr": 6.5, "is_in_doaj": True},
    {"oa_id": "https://openalex.org/S222", "title": "Nature Machine Intelligence",
     "issn": "", "homepage": "", "publisher": "Springer Nature",
     "works_count": 900, "cited_by_count": 40000, "h_index": 90,
     "mean_citedness_2yr": 20.1, "is_in_doaj": False},
]

ABSTRACT_ML = ("We study machine learning models for protein structure "
               "prediction. Machine learning improves structure prediction "
               "accuracy, and deep learning extends machine learning.")


@pytest.fixture()
def mock_rec(monkeypatch):
    monkeypatch.setattr(doaj, "search_journals",
                        lambda q, limit=10: [dict(j) for j in DOAJ_JOURNAL_SEARCH])
    monkeypatch.setattr(openalex, "search_sources",
                        lambda q, limit=10: [dict(s) for s in OPENALEX_SOURCES])


def test_salient_terms_are_deterministic_and_clean():
    text = "The the AND study of machine learning models; machine-learning models!"
    terms = textproc.salient_terms(text, limit=5)
    assert terms == textproc.salient_terms(text, limit=5)   # deterministic
    assert "the" not in terms and "and" not in terms and "of" not in terms
    assert terms[0] == "models"     # hyphenated "machine-learning" is one token
    assert "machine" in terms and "learning" in terms


def test_recommend_flow_scores_merges_and_stores(authed, mock_rec):
    paper = _create(authed, abstract=ABSTRACT_ML,
                    keywords="deep learning, proteomics")
    res = authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    assert res.status_code == 200, res.text
    r = res.json()
    assert "machine" in r["terms"] and "learning" in r["terms"]
    assert len(r["reference_terms"]) == 8
    assert len(r["queries"]) >= 1 and all(" " in q for q in r["queries"])
    assert r["retrieved_at"]

    cands = r["candidates"]
    assert len(cands) == 2
    # same ISSN merged: DOAJ facts + OpenAlex metrics, honest combined source
    jmlr = next(c for c in cands if c["title"] == "Journal of Machine Learning Research")
    assert jmlr["source"] == "doaj+openalex"
    assert jmlr["license"] == "CC BY" and jmlr["apc"] is False
    assert jmlr["works_count"] == 5000 and jmlr["h_index"] == 200
    assert "machine" in jmlr["matched_terms"] and "learning" in jmlr["matched_terms"]
    assert set(jmlr["matched_terms"]) <= set(r["reference_terms"])
    nmi = next(c for c in cands if c["title"] == "Nature Machine Intelligence")
    assert nmi["source"] == "openalex" and nmi["is_in_doaj"] is False
    # honest: only the term its name contains, nothing inflated
    assert nmi["matched_terms"] == ["machine"]
    assert "learning" not in nmi["matched_terms"]
    # sorted by overlap score, then rank
    scores = [c["score_pct"] for c in cands]
    assert scores == sorted(scores, reverse=True)
    assert all(c["retrieved_at"] for c in cands)

    # stored once per paper; a re-run replaces the previous run
    stored = authed.get(f"/api/papers/{paper['id']}/recommendations").json()
    assert stored["recommendation"]["queries"] == r["queries"]
    assert stored["recommendation"]["candidates"] == cands
    authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    con = db.connect()
    try:
        count = con.execute("SELECT COUNT(*) FROM journal_recommendations "
                            "WHERE paper_id = ?", (paper["id"],)).fetchone()[0]
    finally:
        con.close()
    assert count == 1


def test_recommend_requires_usable_text(authed, mock_rec):
    paper = _create(authed, title="The")     # only stopwords, no abstract
    res = authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    assert res.status_code == 422
    assert "abstract" in res.json()["detail"]


def test_recommend_reports_provider_failures_honestly(authed, monkeypatch):
    paper = _create(authed, abstract=ABSTRACT_ML)

    def boom(q, limit=10):
        raise source_base.SourceError("provider returned HTTP 503")

    monkeypatch.setattr(doaj, "search_journals", boom)
    monkeypatch.setattr(openalex, "search_sources", boom)
    r = authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={}).json()
    assert r["candidates"] == []
    assert r["errors"]["doaj"] == "provider returned HTTP 503"
    assert r["errors"]["openalex"] == "provider returned HTTP 503"
    # the failed run is still stored as an honest record
    stored = authed.get(f"/api/papers/{paper['id']}/recommendations").json()
    assert stored["recommendation"]["errors"] == r["errors"]


def test_recommend_survives_one_provider_down(authed, monkeypatch):
    paper = _create(authed, abstract=ABSTRACT_ML)

    def boom(q, limit=10):
        raise source_base.SourceError("provider returned HTTP 500")

    monkeypatch.setattr(doaj, "search_journals", boom)
    monkeypatch.setattr(openalex, "search_sources",
                        lambda q, limit=10: [dict(s) for s in OPENALEX_SOURCES])
    r = authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={}).json()
    assert r["errors"]["doaj"] == "provider returned HTTP 500"
    assert "openalex" not in r["errors"]
    assert len(r["candidates"]) == 2
    assert all(c["source"] == "openalex" for c in r["candidates"])


def test_recommendations_cascade_with_paper_delete(authed, mock_rec):
    paper = _create(authed, abstract=ABSTRACT_ML)
    authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    authed.delete(f"/api/papers/{paper['id']}")
    con = db.connect()
    try:
        count = con.execute("SELECT COUNT(*) FROM journal_recommendations").fetchone()[0]
    finally:
        con.close()
    assert count == 0


# ---------------- Phase 4a: sign-in + merged navigation ----------------

def test_login_accepts_email(client):
    _setup_user(client, "haxno")
    res = client.patch("/api/auth/me", json={"email": "Researcher@Example.EDU"})
    assert res.status_code == 200
    client.post("/api/auth/logout")
    login = client.post("/api/auth/login", json={
        "username": "researcher@example.edu", "password": PASSWORD})
    assert login.status_code == 200, login.text
    assert login.json()["user"]["username"] == "haxno"


def test_shell_navigation_merges_workspaces(client):
    html = client.get("/").text
    assert 'data-nav="papers"' in html
    assert "Papers &amp; submissions" in html
    assert 'data-nav="literature"' in html
    assert "Literature &amp; integrity" in html
    # the old separate navigation entries are gone
    assert 'data-nav="submissions"' not in html
    assert 'data-nav="similarity"' not in html


# ---------------- Phase 4b: extraction ----------------

def _docx_bytes(paragraphs):
    body = "".join(
        f"<w:p><w:r><w:t>{escape(p)}</w:t></w:r></w:p>" for p in paragraphs)
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/'
           'wordprocessingml/2006/main"><w:body>' + body +
           '</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml)
    return buf.getvalue()


def _extract(authed, doc_id):
    res = authed.post(f"/api/documents/{doc_id}/extract")
    assert res.status_code == 200, res.text
    return res.json()


def test_extract_txt_and_docx(authed):
    txt = ("Deep learning for protein structure prediction. "
           "We review forty studies and compare their evaluation methods.")
    doc = _upload(authed, name="notes.txt", content=txt.encode(),
                  title="Review notes", doc_type="notes")
    r = _extract(authed, doc["id"])
    assert r["method"] == "text" and r["char_count"] == len(txt)
    assert r["paragraph_count"] >= 1
    assert "Deep learning" in r["preview"]
    full = authed.get(f"/api/documents/{doc['id']}/text").json()
    assert full["text"] == txt
    assert full["paragraphs"][0]["start"] == 0

    docx = _upload(authed, name="manuscript.docx",
                   content=_docx_bytes(["First paragraph of the manuscript.",
                                        "Second paragraph with results."]),
                   title="DOCX manuscript")
    r = _extract(authed, docx["id"])
    assert r["method"] == "docx"
    full = authed.get(f"/api/documents/{docx['id']}/text").json()
    assert "First paragraph" in full["text"]
    assert "Second paragraph" in full["text"]
    assert len(full["paragraphs"]) == 2


def test_extraction_failures_are_honest(authed):
    doc = _upload(authed, name="old.doc",
                  content=b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"legacy",
                  title="Legacy file")
    res = authed.post(f"/api/documents/{doc['id']}/extract")
    assert res.status_code == 422
    assert "Legacy .doc" in res.json()["detail"]

    pdf = _upload(authed, name="broken.pdf", content=b"%PDF-1.4 not really a pdf",
                  title="Broken PDF")
    res = authed.post(f"/api/documents/{pdf['id']}/extract")
    assert res.status_code == 422

    no_text = _upload(authed, name="empty.txt", content=b"   \n\n ",
                      title="Whitespace only")
    r = _extract(authed, no_text["id"])
    assert r["char_count"] == 0
    assert any("no text" in w.lower() for w in r["warnings"])


def test_extraction_status_tracks_versions(authed):
    doc = _upload(authed, name="v1.txt", content=b"first version text",
                  title="Versioned")
    _extract(authed, doc["id"])
    status = authed.get("/api/lit/extraction-status").json()["documents"]
    row = next(d for d in status if d["id"] == doc["id"])
    assert row["extracted"] is True and row["extracted_version"] == 1
    _version(authed, doc["id"], name="v2.txt", content=b"second version text")
    status = authed.get("/api/lit/extraction-status").json()["documents"]
    row = next(d for d in status if d["id"] == doc["id"])
    assert row["extracted"] is False          # stale text is not reused
    assert row["extracted_version"] == 1


def test_extraction_is_scoped_to_the_owner(authed):
    doc = _upload(authed, name="private.txt", content=b"private text")
    _extract(authed, doc["id"])
    auth.create_user("second", "another-pass-9", "Second User")
    other = TestClient(app)
    assert other.post("/api/auth/login", json={
        "username": "second", "password": "another-pass-9"}).status_code == 200
    _csrf(other)
    assert other.get(f"/api/documents/{doc['id']}/text").status_code == 404
    assert other.post(f"/api/documents/{doc['id']}/extract").status_code == 404


# ---------------- Phase 4b: writing-quality report ----------------

def test_writing_report_is_deterministic_and_honest(authed):
    text = ("The experiment was conducted in a controlled laboratory. "
            "The samples were prepared by the standard method. "
            "Each sample was measured three times and the mean was recorded. "
            "The results were compared with the published values (Smith, 2020). "
            "This approach is widely used in the literature [12]. "
            "The uncertainty was estimated from repeated measurements.")
    r1 = authed.post("/api/writing/report", json={"text": text}).json()
    r2 = authed.post("/api/writing/report", json={"text": text}).json()
    for key in ("words", "sentences", "flesch_reading_ease", "passive_pct",
                "citation_markers", "suggestions"):
        assert r1[key] == r2[key]
    assert r1["citation_markers"] == 2
    assert r1["passive_indicators"] >= 2
    assert r1["readability_level"]
    assert "not an AI detector" in r1["disclaimer"]
    assert r1["suggestions"]
    short = authed.post("/api/writing/report", json={"text": "Too short."})
    assert short.status_code == 422


def test_writing_report_from_extracted_document(authed):
    text = " ".join(["The method was applied and the result was recorded."] * 8)
    doc = _upload(authed, name="draft.txt", content=text.encode(), title="Draft")
    res = authed.post("/api/writing/report", json={"document_id": doc["id"]})
    assert res.status_code == 422           # extraction required first
    _extract(authed, doc["id"])
    r = authed.post("/api/writing/report", json={"document_id": doc["id"]}).json()
    assert r["source"]["kind"] == "document"
    assert r["source"]["title"] == "Draft"
    assert r["words"] > 20


# ---------------- Phase 4b: literature discovery + library ----------------

def _mock_works(monkeypatch):
    calls = {"crossref": 0, "openalex": 0}

    def cr(q, limit=10):
        calls["crossref"] += 1
        return [{"doi": "10.1000/alpha", "title": "Alpha study of wings",
                 "authors": "A. One", "year": 2024, "venue": "Journal A",
                 "url": "https://doi.org/10.1000/alpha"}]

    def oa(q, limit=10):
        calls["openalex"] += 1
        return [{"doi": "https://doi.org/10.1000/alpha",
                 "title": "Alpha study of wings", "authors": "A. One",
                 "year": 2024, "venue": "Journal A", "cited_by_count": 7,
                 "open_access": True, "oa_url": "https://example.org/a.pdf",
                 "oa_id": "https://openalex.org/W1"},
                {"doi": "", "title": "Beta review of methods",
                 "authors": "B. Two", "year": 2023, "venue": "Journal B",
                 "external_id": "W2", "cited_by_count": 2}]

    monkeypatch.setattr(crossref, "search_works", cr)
    monkeypatch.setattr(openalex, "search_works", oa)
    return calls


def test_literature_search_merges_and_caches(authed, monkeypatch):
    calls = _mock_works(monkeypatch)
    r = authed.post("/api/lit/search", json={"query": "wing study"}).json()
    assert len(r["results"]) == 2
    alpha = next(x for x in r["results"] if "Alpha" in x["title"])
    assert alpha["doi"] == "10.1000/alpha"
    assert set(alpha["providers"]) == {"crossref", "openalex"}
    assert alpha["cited_by_count"] == 7 and alpha["open_access"] is True
    assert alpha["retrieved_at"]
    beta = next(x for x in r["results"] if "Beta" in x["title"])
    assert beta["source"] == "openalex"
    assert r["usage"]["crossref"]["used"] == 1
    # identical query is served from the local 24 h cache
    r2 = authed.post("/api/lit/search", json={"query": "wing study"}).json()
    assert calls == {"crossref": 1, "openalex": 1}
    assert all(r2["cached"].values())
    assert len(r2["results"]) == 2


def test_literature_search_reports_provider_failure_and_quota(authed, monkeypatch):
    def boom(q, limit=10):
        raise source_base.SourceError("HTTP 503")

    monkeypatch.setattr(crossref, "search_works", boom)
    monkeypatch.setattr(openalex, "search_works", lambda q, limit=10: [])
    r = authed.post("/api/lit/search", json={"query": "failure case"}).json()
    assert "HTTP 503" in r["errors"]["crossref"]
    assert r["results"] == []

    monkeypatch.setattr(literature, "DAILY_CALL_LIMIT", 1)
    authed.post("/api/lit/search", json={"query": "second query"})
    r = authed.post("/api/lit/search", json={"query": "third query"}).json()
    assert "limit" in r["errors"]["crossref"].lower()
    assert authed.post("/api/lit/search", json={"query": "x"}).status_code == 422


def test_library_save_dedupes_and_updates(authed, monkeypatch):
    _mock_works(monkeypatch)
    r = authed.post("/api/lit/search", json={"query": "wing study"}).json()
    alpha = next(x for x in r["results"] if "Alpha" in x["title"])
    saved = authed.post("/api/lit/library", json=alpha).json()
    assert saved["duplicate"] is False and saved["doi"] == "10.1000/alpha"
    # same DOI with different case and extra whitespace is a duplicate
    av = authed.post("/api/lit/library", json={
        "title": "Alpha study, retitled", "doi": "10.1000/ALPHA "}).json()
    assert av["duplicate"] is True and av["id"] == saved["id"]
    assert len(authed.get("/api/lit/library").json()["items"]) == 1
    patched = authed.patch(f"/api/lit/library/{saved['id']}",
                           json={"notes": "Key baseline", "tags": "wings"}).json()
    assert patched["notes"] == "Key baseline"
    assert len(authed.get("/api/lit/library?q=baseline").json()["items"]) == 1
    assert authed.delete(f"/api/lit/library/{saved['id']}").status_code == 200
    assert authed.get("/api/lit/library").json()["items"] == []


def test_comparison_matrix_only_prefills_real_fields(authed):
    saved = authed.post("/api/lit/library", json={
        "title": "Real study", "authors": "C. Three", "year": 2022,
        "venue": "Journal C", "source": "manual"}).json()
    m = authed.post("/api/comparisons", json={"title": "Methods matrix"}).json()
    assert m["columns"][0] == "Authors"
    assert m["rows"] == []
    m = authed.post(f"/api/comparisons/{m['id']}/rows",
                    json={"source_id": saved["id"]}).json()
    row = m["rows"][0]
    assert row["label"] == "Real study"
    assert row["values"] == {"Authors": "C. Three", "Year": "2022",
                             "Venue": "Journal C"}   # nothing invented
    m = authed.patch(f"/api/comparisons/rows/{row['id']}", json={
        "values": {"Method": "Cohort study", "NotAColumn": "ignored"}}).json()
    assert m["rows"][0]["values"]["Method"] == "Cohort study"
    assert "NotAColumn" not in m["rows"][0]["values"]
    assert authed.delete(f"/api/comparisons/rows/{row['id']}").status_code == 200
    assert authed.delete(f"/api/comparisons/{m['id']}").status_code == 200
    assert authed.get(f"/api/comparisons/{m['id']}").status_code == 404


# ---------------- Phase 4b: local similarity ----------------

SOURCE_TEXT = (
    "The experiment was conducted in a controlled laboratory with standard "
    "equipment and calibrated instruments. Each sample was measured three "
    "times and the mean value was recorded for analysis. "
    "The uncertainty was estimated from repeated measurements and reported "
    "with the results in the main table. "
    "The findings were compared with published values from earlier studies "
    "and the differences were discussed in detail.")


def test_similarity_unit_identical_and_disjoint():
    identical = simlib.compare(
        {"id": "a", "title": "A", "text": SOURCE_TEXT, "paragraphs": []},
        [{"id": "b", "title": "B", "text": SOURCE_TEXT, "paragraphs": []}])
    assert identical["overall_pct"] == 100.0
    assert identical["compared"][0]["jaccard_pct"] == 100.0
    assert identical["compared"][0]["cosine_pct"] == 100.0

    disjoint_text = " ".join(f"quantum{i} photon{i} lattice{i} entropy{i}"
                             for i in range(30))
    disjoint = simlib.compare(
        {"id": "a", "title": "A", "text": SOURCE_TEXT, "paragraphs": []},
        [{"id": "b", "title": "B", "text": disjoint_text, "paragraphs": []}])
    assert disjoint["overall_pct"] == 0.0
    assert disjoint["passages"] == []
    assert "not a plagiarism determination" in disjoint["disclaimer"]


def test_similarity_run_is_stored_and_reports_limits(authed):
    src = _upload(authed, name="source.txt", content=SOURCE_TEXT.encode(),
                  title="Source draft")
    copied = "Introductory sentence written by the second author. " + SOURCE_TEXT
    tgt = _upload(authed, name="target.txt", content=copied.encode(),
                  title="Target manuscript")
    _extract(authed, src["id"])
    _extract(authed, tgt["id"])
    r = authed.post("/api/similarity/run", json={
        "document_id": src["id"], "target_ids": [tgt["id"]]}).json()
    assert r["overall_pct"] > 50
    assert r["closest_document"] == "Target manuscript"
    assert r["passages"] and r["passages"][0]["score_pct"] >= 30
    assert "not a plagiarism determination" in r["disclaimer"]
    assert "does not search the web" in r["disclaimer"]
    latest = authed.get(f"/api/similarity/{src['id']}").json()
    assert latest["latest"]["run_id"] == r["run_id"]
    assert latest["history"][0]["overall"] == r["overall_pct"]


def test_similarity_requires_extracted_targets(authed):
    src = _upload(authed, name="s.txt", content=SOURCE_TEXT.encode(), title="S")
    tgt = _upload(authed, name="t.txt", content=b"different text entirely",
                  title="T")
    _extract(authed, src["id"])
    res = authed.post("/api/similarity/run", json={
        "document_id": src["id"], "target_ids": [tgt["id"]]})
    assert res.status_code == 422
    assert "extracted text" in res.json()["detail"]
    res = authed.post("/api/similarity/run", json={
        "document_id": src["id"], "target_ids": []})
    assert res.status_code == 422


# ---------------- Phase 4b: authorship / AI-use declaration ----------------

def test_authorship_declaration_is_signed_and_append_only(authed):
    paper = _create(authed)
    short = authed.post(f"/api/papers/{paper['id']}/declaration",
                        json={"statement": "too short"})
    assert short.status_code == 422
    missing_tools = authed.post(f"/api/papers/{paper['id']}/declaration", json={
        "statement": "AI tools were used for language editing only.",
        "ai_used": True})
    assert missing_tools.status_code == 422
    d = authed.post(f"/api/papers/{paper['id']}/declaration", json={
        "statement": "AI tools were used for language editing only.",
        "ai_used": True, "tools": "Example LLM",
        "scope": "grammar and clarity editing"}).json()
    assert d["created_by"] == "haxno" and d["created_at"]
    assert d["ai_used"] is True
    assert "Example LLM" in d["disclosure"]
    assert "not independently verified" in d["attestation"]
    second = authed.post(f"/api/papers/{paper['id']}/declaration", json={
        "statement": "No generative AI was used in this work.",
        "ai_used": False}).json()
    state = authed.get(f"/api/papers/{paper['id']}/declaration").json()
    assert state["latest"]["id"] == second["id"]
    assert len(state["history"]) == 2          # earlier attestation preserved
    authed.delete(f"/api/papers/{paper['id']}")
    con = db.connect()
    try:
        assert con.execute("SELECT COUNT(*) FROM authorship_declarations"
                           ).fetchone()[0] == 0
    finally:
        con.close()


# ---------------- Phase 4c: research home feed + private follows ----------------

def _feed_item(**overrides):
    """A realistic normalized OpenAlex feed item (no network)."""
    today = date.today()
    item = {
        "oa_id": "https://openalex.org/W100",
        "doi": "10.1000/feed-one",
        "title": "A real recent article on wing aeroelasticity",
        "authors": "Ada Real, Bob Real",
        "year": today.year,
        "venue": "Journal of Real Results",
        "type": "article",
        "publication_date": (today - timedelta(days=2)).isoformat(),
        "citations_openalex": 3,
        "open_access": True,
        "url": "https://doi.org/10.1000/feed-one",
        "external_id": "https://openalex.org/W100",
        "author_details": [
            {"openalex_id": "https://openalex.org/A1", "name": "Ada Real",
             "orcid": "0000-0002-1234-5678", "institution": "Real University"},
            {"openalex_id": "https://openalex.org/A2", "name": "Bob Real",
             "orcid": "", "institution": ""},
        ],
        "is_retracted": False,
    }
    item.update(overrides)
    return item


def _mock_feed(monkeypatch, items=None, error=None):
    calls = []

    def fake_recent(**kwargs):
        calls.append(kwargs)
        if error:
            raise source_base.SourceError(error)
        return [dict(i) for i in (items or [])]

    monkeypatch.setattr(openalex, "recent_works", fake_recent)
    return calls


def test_feed_validation_drops_future_retracted_and_non_articles():
    today = date.today()
    assert homefeed._sane(_feed_item(), today)
    assert not homefeed._sane(
        _feed_item(publication_date=(today + timedelta(days=1)).isoformat()), today)
    assert not homefeed._sane(_feed_item(publication_date="2203-01-01"), today)
    assert not homefeed._sane(_feed_item(type="dataset"), today)
    assert not homefeed._sane(_feed_item(is_retracted=True), today)
    assert not homefeed._sane(_feed_item(title="   "), today)
    assert not homefeed._sane(_feed_item(publication_date="not-a-date"), today)

    dupes = [_feed_item(),
             _feed_item(title="Retitled duplicate", doi="10.1000/FEED-ONE"),
             _feed_item(doi="", title="Same   title"),
             _feed_item(doi="", title="same title!")]
    assert len(homefeed._dedupe(dupes)) == 2   # DOI and normalized-title dedupe


def test_feed_never_personalizes_from_demo_papers(authed, monkeypatch):
    assert authed.post("/api/demo/load").status_code == 200
    calls = _mock_feed(monkeypatch, [_feed_item()])
    r = authed.get("/api/feed").json()
    assert r["mode"] == "broad"          # demo records must not steer the feed
    assert r["queries"] == []
    assert calls[0]["search"] == ""
    assert len(r["items"]) == 1
    assert r["follow_limit"] == 20
    assert "not a complete or real-time record" in r["disclaimer"]


def test_feed_personalizes_from_real_papers_and_filters_bad_records(authed, monkeypatch):
    authed.post("/api/demo/load")
    _create(authed, title="Deep learning for protein structure prediction",
            abstract="Neural networks predict protein structure from sequence.",
            keywords="deep learning protein structure")
    future = _feed_item(doi="10.1000/future", title="Future work",
                        publication_date=(date.today() + timedelta(days=30)).isoformat())
    dataset = _feed_item(doi="10.1000/data", title="A dataset", type="dataset")
    retracted = _feed_item(doi="10.1000/retracted", title="Retracted work",
                           is_retracted=True)
    calls = _mock_feed(monkeypatch, [_feed_item(), future, dataset, retracted])

    r = authed.get("/api/feed").json()
    assert r["mode"] == "personalized"
    assert r["queries"]
    assert all("demo" not in q for q in r["queries"])
    assert all(c["search"] for c in calls)      # no broad query was used
    assert [i["doi"] for i in r["items"]] == ["10.1000/feed-one"]
    assert r["filtered_out"] == 3
    assert [a["display_name"] for a in r["suggested_authors"]] == ["Ada Real", "Bob Real"]
    assert r["suggested_authors"][0]["institution"] == "Real University"

    # follows are excluded from suggestions on the next (cached) read
    authed.post("/api/feed/follows", json={
        "openalex_id": "A1", "display_name": "Ada Real"})
    r2 = authed.get("/api/feed").json()
    assert [a["openalex_id"] for a in r2["suggested_authors"]] == ["https://openalex.org/A2"]


def test_feed_cache_refresh_cooldown_and_quota(authed, monkeypatch):
    calls = _mock_feed(monkeypatch, [_feed_item()])
    first = authed.get("/api/feed").json()
    assert first["mode"] == "broad" and first["cached"] is False
    assert len(calls) == 1 and first["usage"]["used"] == 1

    second = authed.get("/api/feed").json()
    assert second["cached"] is True and len(calls) == 1
    assert second["items"][0]["doi"] == "10.1000/feed-one"

    cooled = authed.post("/api/feed/refresh").json()
    assert cooled["cached"] is True and cooled["cooldown_seconds"] > 0
    assert len(calls) == 1                   # cooldown blocks the live call

    monkeypatch.setattr(homefeed, "REFRESH_COOLDOWN_MINUTES", 0)
    refreshed = authed.post("/api/feed/refresh").json()
    assert refreshed["cached"] is False and len(calls) == 2
    assert refreshed["usage"]["used"] == 2


def test_feed_provider_failure_is_honest_and_labels_stale_cache(authed, monkeypatch):
    _mock_feed(monkeypatch, [_feed_item()])
    assert authed.get("/api/feed").json()["items"]

    monkeypatch.setattr(homefeed, "REFRESH_COOLDOWN_MINUTES", 0)

    def boom(**kwargs):
        raise source_base.SourceError("HTTP 503")

    monkeypatch.setattr(openalex, "recent_works", boom)
    stale = authed.post("/api/feed/refresh").json()
    assert stale["stale"] is True and stale["cached"] is True
    assert stale["items"][0]["doi"] == "10.1000/feed-one"
    assert "HTTP 503" in stale["errors"]["openalex"]

    con = db.connect()
    try:
        with con:
            con.execute("DELETE FROM search_cache")
    finally:
        con.close()
    fresh = authed.get("/api/feed").json()
    assert fresh["cached"] is False and fresh["stale"] is False
    assert fresh["items"] == []              # nothing simulated on failure
    assert "HTTP 503" in fresh["errors"]["openalex"]


def test_private_follows_crud_dedupe_limit_and_scoping(authed, monkeypatch):
    res = authed.post("/api/feed/follows", json={
        "openalex_id": "a123", "display_name": "Ada Real",
        "orcid": "https://orcid.org/0000-0002-1234-5678",
        "institution": "Real University"})
    assert res.status_code == 200
    f1 = res.json()
    assert f1["openalex_id"] == "https://openalex.org/A123"   # normalized
    assert f1["orcid"] == "0000-0002-1234-5678"
    assert f1["user_id"] and f1["duplicate"] is False

    dup = authed.post("/api/feed/follows", json={
        "openalex_id": "https://openalex.org/A123",
        "display_name": "Ada Real"}).json()
    assert dup["duplicate"] is True and dup["id"] == f1["id"]
    assert len(authed.get("/api/feed/follows").json()["follows"]) == 1

    assert authed.post("/api/feed/follows", json={
        "openalex_id": "not-an-id", "display_name": "X"}).status_code == 422
    assert authed.post("/api/feed/follows", json={
        "openalex_id": "A9", "display_name": "   "}).status_code == 422

    # follows are scoped to the signed-in user
    assert homefeed.unfollow("someone-else", f1["id"]) is False

    monkeypatch.setattr(homefeed, "MAX_FOLLOWS", 2)
    authed.post("/api/feed/follows", json={"openalex_id": "A2", "display_name": "Bob"})
    over = authed.post("/api/feed/follows", json={
        "openalex_id": "A3", "display_name": "Cara"})
    assert over.status_code == 422 and "up to 2" in over.json()["detail"]

    assert authed.delete("/api/feed/follows/" + f1["id"]).status_code == 200
    assert authed.delete("/api/feed/follows/" + f1["id"]).status_code == 404


def test_following_feed_queries_only_followed_author_ids(authed, monkeypatch):
    empty = authed.get("/api/feed/following").json()
    assert empty["items"] == [] and "not following" in empty["message"]

    authed.post("/api/feed/follows", json={
        "openalex_id": "A1", "display_name": "Ada Real"})
    calls = _mock_feed(monkeypatch, [_feed_item()])
    r = authed.get("/api/feed/following").json()
    assert calls[0]["author_ids"] == ["https://openalex.org/A1"]
    assert len(r["follows"]) == 1 and len(r["items"]) == 1
    assert r["follow_limit"] == 20
    assert "not a complete or real-time record" in r["disclaimer"]

    cached = authed.get("/api/feed/following").json()
    assert cached["cached"] is True and len(calls) == 1


def test_feed_endpoints_require_authentication(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    anon = TestClient(app)
    assert anon.get("/api/feed").status_code == 401
    assert anon.get("/api/feed/following").status_code == 401
    assert anon.post("/api/feed/refresh").status_code == 401
    assert anon.get("/api/feed/follows").status_code == 401


# ---------------- Phase 6: submission workspace ----------------

PACK_TASKS = ("task_guidelines", "task_coauthors", "task_references",
              "task_corresponding")


def _pack_tasks(done=True):
    return [{"key": key, "status": "done" if done else "todo"}
            for key in PACK_TASKS]


def _save_pack(client, paper_id, journal, tasks=None, **overrides):
    body = {
        "journal_name": journal,
        "checklist": _pack_tasks() if tasks is None else tasks,
        "include_declaration": False,
    }
    body.update(overrides)
    return client.post(f"/api/papers/{paper_id}/submission-pack", json=body)


def test_submission_pack_uses_only_stored_metadata(authed, mock_rec):
    authed.patch("/api/auth/me", json={
        "affiliation": "Real Institute of Technology",
        "email": "author@example.org"})
    paper = _create(authed, abstract=ABSTRACT_ML,
                    keywords="deep learning, proteomics")
    assert authed.post(f"/api/papers/{paper['id']}/recommend-journals",
                       json={}).status_code == 200

    data = authed.get(f"/api/papers/{paper['id']}/submission-pack").json()
    assert data["pack"] is None and data["history"] == []
    titles = [o["title"] for o in data["journal_options"]]
    assert "Journal of Machine Learning Research" in titles
    assert "Nature Machine Intelligence" in titles

    res = authed.post(f"/api/papers/{paper['id']}/submission-pack/preview",
                      json={
                          "journal_name": "Journal of Machine Learning Research",
                          "checklist": _pack_tasks(False),
                      })
    assert res.status_code == 200, res.text
    p = res.json()
    facts = p["facts"]
    assert facts["license"] == "CC BY" and facts["apc"] is False
    assert facts["is_in_doaj"] is True
    assert facts["publication_time_weeks"] == 10
    assert facts["source"] == "doaj+openalex" and facts["retrieved_at"]

    letter = p["cover_letter"]
    assert paper["title"] in letter and "T. Tester" in letter
    assert "Journal of Machine Learning Research" in letter
    assert "Real Institute of Technology" in letter
    assert "author@example.org" in letter
    assert "Dr. Local" in letter
    for claim in ("novel", "significant", "impact factor", "excellent fit",
                  "accept", "we believe"):
        assert claim not in letter.lower()
    # provider facts are not smuggled into the author's letter
    assert "CC BY" not in letter and "1533-7928" not in letter

    statuses = {i["key"]: i["status"] for i in p["checklist"]}
    assert statuses["journal"] == "done"
    assert statuses["doaj"] == "done"
    assert statuses["license"] == "done" and statuses["apc"] == "done"
    assert statuses["task_guidelines"] == "todo"
    required = {i["key"] for i in p["checklist"] if i["required"]}
    assert required == {"journal", "title", "authors", *PACK_TASKS}


def test_submission_pack_unknown_journal_facts_stay_unknown(authed):
    paper = _create(authed)
    journal = "Journal Without Stored Metadata"
    p = authed.post(f"/api/papers/{paper['id']}/submission-pack/preview",
                    json={"journal_name": journal,
                          "checklist": _pack_tasks()}).json()
    facts = p["facts"]
    assert facts["journal_name"] == journal
    for key in ("publisher", "issn", "license", "review_process", "source",
                "retrieved_at"):
        assert facts[key] == ""
    assert facts["apc"] is None and facts["is_in_doaj"] is None
    assert facts["publication_time_weeks"] is None

    statuses = {i["key"]: i["status"] for i in p["checklist"]}
    assert statuses["journal"] == "done"
    for key in ("doaj", "license", "apc", "review", "publication_time"):
        assert statuses[key] == "unknown"
    unknown_items = [i for i in p["checklist"]
                     if i["status"] == "unknown" and i["source"] == "journal"]
    assert unknown_items
    assert all("stored" in i["detail"].lower() for i in unknown_items)

    # Unknown provider facts are labelled, never blocking: only explicit
    # required items gate approval.
    saved = _save_pack(authed, paper["id"], journal)
    assert saved.status_code == 200, saved.text
    approved = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve")
    assert approved.status_code == 200, approved.text


def test_submission_journal_options_exclude_non_journals(authed):
    paper = _create(authed)
    now = "2026-11-29T00:00:00+00:00"
    candidates = [
        {"title": "A Real Journal", "type": "journal", "source": "openalex",
         "retrieved_at": now, "is_in_doaj": False},
        {"title": "A Workshop", "type": "conference", "source": "openalex",
         "retrieved_at": now},
        {"title": "A Repository", "type": "repository", "source": "openalex",
         "retrieved_at": now},
        {"title": "Legacy Journal Without Type", "source": "openalex",
         "retrieved_at": now},
    ]
    db.save_recommendations(paper["id"], ["test"], {
        "candidates": candidates, "retrieved_at": now})
    data = authed.get(f"/api/papers/{paper['id']}/submission-pack").json()
    titles = [o["title"] for o in data["journal_options"]]
    assert titles == ["A Real Journal", "Legacy Journal Without Type"]


def test_submission_known_negative_facts_are_done_not_todo(authed):
    paper = _create(authed)
    now = "2026-11-29T00:00:00+00:00"
    db.save_recommendations(paper["id"], ["test"], {
        "retrieved_at": now,
        "candidates": [{
            "title": "A Journal With APC", "type": "journal", "source": "doaj",
            "apc": True, "is_in_doaj": False, "license": "CC BY",
            "review_process": "Double anonymous peer review",
            "publication_time_weeks": 12, "retrieved_at": now,
        }],
    })
    p = authed.post(f"/api/papers/{paper['id']}/submission-pack/preview",
                    json={"journal_name": "A Journal With APC",
                          "checklist": _pack_tasks()}).json()
    statuses = {i["key"]: i["status"] for i in p["checklist"]}
    details = {i["key"]: i["detail"] for i in p["checklist"]}
    for key in ("doaj", "license", "apc", "review", "publication_time"):
        assert statuses[key] == "done"
    assert "Not listed" in details["doaj"]
    assert "confirm funding" in details["apc"]
    required = {i["key"] for i in p["checklist"] if i["required"]}
    assert "doaj" not in required and "apc" not in required


def test_submission_approval_gate_and_audit(authed, mock_rec):
    paper = _create(authed, abstract=ABSTRACT_ML)
    authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    journal = "Journal of Machine Learning Research"
    draft = _save_pack(authed, paper["id"], journal,
                       tasks=_pack_tasks(False))
    assert draft.status_code == 200 and draft.json()["state"] == "draft"

    blocked = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve")
    assert blocked.status_code == 422
    detail = blocked.json()["detail"]
    for label in ("author guidelines", "co-authors", "Reference list",
                  "Corresponding author"):
        assert label in detail
    stored = authed.get(
        f"/api/papers/{paper['id']}/submission-pack").json()["pack"]
    assert stored["state"] == "draft" and stored["approved_at"] == ""

    saved = _save_pack(authed, paper["id"], journal)
    assert saved.status_code == 200
    approved = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve")
    assert approved.status_code == 200, approved.text
    pack = approved.json()
    assert pack["state"] == "approved"
    assert pack["approved_by"] == "haxno" and pack["approved_at"]
    assert pack["submitted_at"] == ""

    again = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve")
    assert again.status_code == 422
    events = authed.get(f"/api/papers/{paper['id']}").json()["events"]
    event = next(e for e in events
                 if e["event_type"] == "submission_approved")
    assert event["actor"] == "haxno" and event["created_at"]
    assert journal in event["note"]
    # Approval is not submission: the paper's lifecycle is untouched.
    assert authed.get(
        f"/api/papers/{paper['id']}").json()["status"] == "idea"


def test_submission_marking_updates_paper_and_history(authed, mock_rec):
    paper = _create(authed, abstract=ABSTRACT_ML)
    authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    _save_pack(authed, paper["id"], "Journal of Machine Learning Research")

    early = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/submit")
    assert early.status_code == 422 and "Approve" in early.json()["detail"]

    assert authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve"
    ).status_code == 200
    res = authed.post(f"/api/papers/{paper['id']}/submission-pack/submit")
    assert res.status_code == 200, res.text
    pack = res.json()
    assert pack["state"] == "submitted" and pack["submitted_at"]

    full = authed.get(f"/api/papers/{paper['id']}").json()
    assert full["status"] == "submitted"
    assert full["submission_date"] == date.today().isoformat()
    marked = next(e for e in full["events"]
                  if e["event_type"] == "submission_marked")
    assert marked["actor"] == "haxno" and marked["created_at"]
    change = next(e for e in full["events"]
                  if e["event_type"] == "status_change"
                  and e["to_status"] == "submitted")
    assert change["from_status"] == "idea"
    assert "submission pack" in change["note"].lower()
    assert authed.post(
        f"/api/papers/{paper['id']}/submission-pack/submit"
    ).status_code == 422


def test_new_submission_attempt_preserves_prior_pack(authed, mock_rec):
    paper = _create(authed, abstract=ABSTRACT_ML)
    authed.post(f"/api/papers/{paper['id']}/recommend-journals", json={})
    journal = "Journal of Machine Learning Research"
    first = _save_pack(authed, paper["id"], journal).json()
    authed.post(f"/api/papers/{paper['id']}/submission-pack/approve")
    authed.post(f"/api/papers/{paper['id']}/submission-pack/submit")

    new = _save_pack(authed, paper["id"], journal, tasks=_pack_tasks(False))
    assert new.status_code == 200, new.text
    second = new.json()
    assert second["id"] != first["id"] and second["state"] == "draft"

    data = authed.get(
        f"/api/papers/{paper['id']}/submission-pack").json()
    assert data["pack"]["id"] == second["id"]
    assert [h["state"] for h in data["history"]] == ["draft", "submitted"]
    assert data["history"][1]["id"] == first["id"]
    assert data["history"][1]["submitted_at"]


def test_submission_export_is_plain_text_and_labels_unknowns(authed):
    paper = _create(authed)
    export = f"/api/papers/{paper['id']}/submission-pack/export"
    assert authed.get(export).status_code == 404

    journal = "Journal Without Stored Metadata"
    assert _save_pack(authed, paper["id"], journal).status_code == 200
    assert authed.post(
        f"/api/papers/{paper['id']}/submission-pack/approve"
    ).status_code == 200
    res = authed.get(export)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/plain")
    assert "attachment" in res.headers["content-disposition"]
    text = res.text
    assert paper["title"] in text and "T. Tester" in text
    assert journal in text
    assert "Unknown — not stored" in text
    assert "State: APPROVED" in text
    assert "CHECKLIST" in text and "COVER LETTER" in text
    assert "[x]" in text and "[?]" in text
    assert "does not predict acceptance" in text
    assert "None" not in text and "nan" not in text


def test_submission_pack_requires_auth_and_cascades(authed):
    paper = _create(authed)
    assert _save_pack(authed, paper["id"],
                      "Journal Without Stored Metadata").status_code == 200
    anon = TestClient(app)
    assert anon.get(
        f"/api/papers/{paper['id']}/submission-pack").status_code == 401
    assert anon.get(
        f"/api/papers/{paper['id']}/submission-pack/export").status_code == 401

    assert authed.delete("/api/papers/" + paper["id"]).status_code == 200
    con = db.connect()
    try:
        assert con.execute(
            "SELECT COUNT(*) FROM submission_packs").fetchone()[0] == 0
    finally:
        con.close()


def test_submission_declaration_is_opt_in_and_verbatim(authed):
    paper = _create(authed)
    declaration = authed.post(f"/api/papers/{paper['id']}/declaration", json={
        "statement": "AI tools were used for language editing only.",
        "ai_used": True, "tools": "Example LLM",
        "scope": "grammar and clarity editing"}).json()
    journal = "Journal Without Stored Metadata"
    base = {"journal_name": journal, "checklist": _pack_tasks()}

    without = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/preview",
        json={**base, "include_declaration": False}).json()
    assert declaration["disclosure"] not in without["cover_letter"]
    assert "Example LLM" not in without["cover_letter"]

    with_decl = authed.post(
        f"/api/papers/{paper['id']}/submission-pack/preview",
        json={**base, "include_declaration": True}).json()
    assert declaration["disclosure"] in with_decl["cover_letter"]

    saved = authed.post(
        f"/api/papers/{paper['id']}/submission-pack",
        json={**base, "include_declaration": True}).json()
    assert saved["include_declaration"] is True
    assert saved["declaration_text"] == declaration["disclosure"]
    assert declaration["disclosure"] in authed.get(
        f"/api/papers/{paper['id']}/submission-pack/export").text

    saved2 = authed.post(
        f"/api/papers/{paper['id']}/submission-pack",
        json={**base, "include_declaration": False}).json()
    assert saved2["id"] == saved["id"]
    assert saved2["include_declaration"] is False
    assert saved2["declaration_text"] == ""
    assert "Not included in this pack." in authed.get(
        f"/api/papers/{paper['id']}/submission-pack/export").text
