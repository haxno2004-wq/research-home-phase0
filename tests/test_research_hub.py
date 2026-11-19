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

import pytest
from fastapi.testclient import TestClient

from research_hub import db, storage, textproc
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
    assert "Papers &amp; Submissions" in html
    assert 'data-nav="literature"' in html
    assert "Literature &amp; Integrity" in html
    # the old separate navigation entries are gone
    assert 'data-nav="submissions"' not in html
    assert 'data-nav="similarity"' not in html
