"""Phase 5 tests: ORCID public-record import.

All network access is mocked. The tests cover:
- ORCID iD normalization and ISO 7064 checksum enforcement
- tolerant parsing of the public /works payload (dedupe, missing titles,
  DOI URLs, partial dates)
- explicit consent, canonical iD transmission and provider failure honesty
- create / link / re-import idempotency, blank authors, demo isolation,
  ambiguous-match skipping
- ORCID rows carrying provenance without inflating Crossref/OpenAlex
  verification counts.
"""
import pytest
from fastapi.testclient import TestClient

from research_hub import db, orcid, storage
from research_hub.app import app
from research_hub.sources import base as source_base

PASSWORD = "correct horse battery"
ORCID_ID = "0000-0002-1825-0097"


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
    client.headers["X-CSRF-Token"] = client.cookies.get("rh_csrf")
    return client


def _user(client):
    return client.get("/api/auth/me").json()


def _create(client, **overrides):
    payload = {"title": "A real local paper", "authors": "T. Tester"}
    payload.update(overrides)
    res = client.post("/api/papers", json=payload)
    assert res.status_code == 200, res.text
    return res.json()


def _work(put=111, title="A real ORCID work", year=2024, doi="",
          venue="Journal of Real Metadata", kind="journal-article",
          url="", month="", day=""):
    date = {}
    if year is not None:
        date["year"] = {"value": str(year)}
        if month:
            date["month"] = {"value": str(month)}
        if day:
            date["day"] = {"value": str(day)}
    external = []
    if doi:
        external.append({"external-id-type": "doi",
                         "external-id-value": doi,
                         "external-id-url": {"value": f"https://doi.org/{doi}"}})
    return {
        "put-code": put,
        "title": {"title": {"value": title}},
        "journal-title": {"value": venue} if venue else None,
        "type": kind,
        "publication-date": date,
        "external-ids": {"external-id": external},
        "url": {"value": url} if url else None,
    }


def _parsed_work(**kwargs):
    return orcid._work_from_summary(_work(**kwargs))


def _patch_fetch(monkeypatch, works, skipped=0):
    def fake_fetch(oid):
        return {"orcid": oid, "works": [dict(w) for w in works],
                "skipped": skipped}
    monkeypatch.setattr(orcid, "fetch_works", fake_fetch)


def _import(client, **body):
    payload = {"consent": True}
    payload.update(body)
    return client.post("/api/orcid/import", json=payload)


# ---------------- iD normalization ----------------

def test_normalize_orcid_accepts_common_forms():
    expected = ORCID_ID
    for value in (ORCID_ID, "0000000218250097", "0000 0002 1825 0097",
                  "ORCID: 0000-0002-1825-0097",
                  "https://orcid.org/0000-0002-1825-0097",
                  "http://www.orcid.org/0000-0002-1825-0097/"):
        assert orcid.normalize_orcid(value) == expected


def test_normalize_orcid_supports_x_checksum_and_lowercase():
    # Valid ISO 7064 11,2 check digit X.
    assert orcid.normalize_orcid("0000-0002-1825-002x") == \
        "0000-0002-1825-002X"


def test_normalize_orcid_rejects_bad_checksum_and_garbage():
    for value in ("0000-0002-1825-0098", "0000-0002-1825-009", "",
                  "not-an-orcid", "0000-0002-1825-00971", None):
        assert orcid.normalize_orcid(value) == ""


# ---------------- payload parsing ----------------

def test_parse_works_dedupes_and_skips_unusable_summaries():
    no_title = {"put-code": 222, "type": "journal-article"}
    first = _work(put=111, title="First work", year=2024,
                  doi="10.1234/first", month=5,
                  url="https://example.org/first")
    # DOI value missing but the DOI URL is present - the fallback must work.
    first["external-ids"]["external-id"][0]["external-id-value"] = ""
    duplicate_first = _work(put=111, title="First work", year=2024,
                            doi="10.1234/first")
    third = _work(put=333, title="Third work", year=2023, doi="")
    third["title"] = "Third work"          # plain-string title variant
    duplicate_third = dict(third)
    fourth = _work(put=444, title="Fourth work", year=None,
                   doi="10.1234/FOURTH")
    duplicate_fourth = _work(put=555, title="Fourth work alias", year=None,
                             doi="https://doi.org/10.1234/fourth")
    payload = {"group": [
        {"work-summary": [first, duplicate_first]},
        {"work-summary": [no_title]},
        {"work-summary": [third, duplicate_third]},
        {"work-summary": [fourth, duplicate_fourth]},
    ]}

    works, skipped = orcid.parse_works(payload)
    assert [w["title"] for w in works] == ["First work", "Third work",
                                           "Fourth work"]
    assert works[0]["doi"] == "10.1234/first"
    assert works[0]["publication_date"] == "2024-05"
    assert works[0]["venue"] == "Journal of Real Metadata"
    assert works[0]["url"] == "https://example.org/first"
    assert works[1]["work_key"] == "put:333"
    assert works[2]["work_key"] == "put:444"
    assert skipped == 4          # duplicate first, no-title, duplicate third,
                                 # duplicate fourth DOI


def test_parse_works_rejects_unexpected_structure():
    for payload in ([], "", {"items": []}):
        with pytest.raises(source_base.SourceError):
            orcid.parse_works(payload)


def test_parse_works_accepts_empty_group_list():
    assert orcid.parse_works({"group": []}) == ([], 0)


def test_fetch_works_sends_only_the_canonical_orcid(monkeypatch):
    calls = {}

    def fake_get(url, params=None, not_found_ok=False):
        calls["url"] = url
        calls["not_found_ok"] = not_found_ok
        return {"group": [{"work-summary": [_work()]}]}

    monkeypatch.setattr(source_base, "get_json", fake_get)
    result = orcid.fetch_works("https://orcid.org/0000-0002-1825-0097")
    assert calls["url"] == (f"https://pub.orcid.org/v3.0/{ORCID_ID}/works")
    assert calls["not_found_ok"] is True
    assert result["orcid"] == ORCID_ID
    assert len(result["works"]) == 1


def test_fetch_works_invalid_id_never_calls_the_provider(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("provider must not be contacted")
    monkeypatch.setattr(source_base, "get_json", boom)
    with pytest.raises(orcid.InvalidOrcid):
        orcid.fetch_works("0000-0002-1825-0098")


def test_fetch_works_404_is_an_honest_source_error(monkeypatch):
    monkeypatch.setattr(source_base, "get_json",
                        lambda *a, **k: None)
    with pytest.raises(source_base.SourceError):
        orcid.fetch_works(ORCID_ID)


# ---------------- API consent and validation ----------------

def test_import_requires_explicit_consent(authed):
    res = authed.post("/api/orcid/import", json={"orcid": ORCID_ID})
    assert res.status_code == 400
    assert "consent" in res.json()["detail"].lower()
    assert db.list_papers() == []
    assert db.latest_orcid_import(_user(authed)["id"]) is None


def test_import_rejects_invalid_orcid(authed):
    res = _import(authed, orcid="0000-0002-1825-0098")
    assert res.status_code == 422
    assert "valid ORCID" in res.json()["detail"]
    assert db.list_papers() == []


# ---------------- import behaviour ----------------

def test_import_creates_labelled_paper_without_inventing_authors(
        authed, monkeypatch):
    _patch_fetch(monkeypatch, [_parsed_work(
        put=111, title="Public ORCID work", year=2024,
        doi="10.1234/orcid.2024.1", venue="Journal of Real Metadata",
        month=5, url="https://example.org/work")])
    authed.patch("/api/auth/me", json={"orcid": ORCID_ID})

    res = _import(authed)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "ok"
    assert (body["created"], body["linked"], body["skipped"],
            body["total"]) == (1, 0, 0, 1)
    assert body["orcid"] == ORCID_ID
    assert body["imported_at"]

    papers = db.list_papers()
    assert len(papers) == 1
    paper = papers[0]
    assert paper["title"] == "Public ORCID work"
    assert paper["authors"] == ""        # never inferred from ORCID
    assert paper["status"] == "published"
    assert paper["doi"] == "10.1234/orcid.2024.1"
    assert paper["venue"] == "Journal of Real Metadata"
    assert paper["publication_date"] == "2024-05"
    assert paper["is_demo"] == 0
    assert "public ORCID record" in paper["notes"]
    assert "did not include an author list" in paper["notes"]
    assert "not invented" in paper["notes"]

    detail = authed.get(f"/api/papers/{paper['id']}").json()
    assert len(detail["sources"]) == 1
    source = detail["sources"][0]
    assert source["source"] == "orcid"
    assert source["retrieved_at"]
    assert source["data"]["authors"] == ""
    assert source["data"]["orcid"] == ORCID_ID
    assert source["data"]["retrieved_via"] == "ORCID public API v3.0"

    portfolio = authed.get("/api/portfolio").json()
    assert portfolio["verified"]["papers_verified"] == 0
    assert portfolio["verified"]["citations_total"] is None
    assert portfolio["orcid_import"]["status"] == "ok"
    assert portfolio["orcid_import"]["created"] == 1
    assert "orcid" in portfolio["papers"][0]["source_names"]


def test_reimport_refreshes_instead_of_duplicating(authed, monkeypatch):
    authed.patch("/api/auth/me", json={"orcid": ORCID_ID})
    _patch_fetch(monkeypatch, [_parsed_work(put=111)])
    assert _import(authed).status_code == 200
    paper_id = db.list_papers()[0]["id"]

    # Same stable ORCID work (put-code), refreshed metadata and title.
    _patch_fetch(monkeypatch, [_parsed_work(
        put=111, title="A real ORCID work (updated title)")])
    second = _import(authed).json()
    assert (second["created"], second["linked"]) == (0, 1)

    papers = db.list_papers()
    assert len(papers) == 1
    assert papers[0]["id"] == paper_id
    sources = authed.get(f"/api/papers/{paper_id}").json()["sources"]
    assert len(sources) == 1
    assert sources[0]["data"]["title"] == \
        "A real ORCID work (updated title)"


def test_import_links_existing_paper_by_doi(authed, monkeypatch):
    existing = _create(authed, title="My own manuscript title",
                       doi="10.5555/EXISTING.2024", year=2024)
    _patch_fetch(monkeypatch, [_parsed_work(
        put=222, title="Publisher-facing title", year=2024,
        doi="10.5555/existing.2024")])

    body = _import(authed, orcid=ORCID_ID).json()
    assert (body["created"], body["linked"]) == (0, 1)
    assert len(db.list_papers()) == 1
    assert db.list_papers()[0]["id"] == existing["id"]
    assert db.list_papers()[0]["title"] == "My own manuscript title"
    sources = authed.get(f"/api/papers/{existing['id']}").json()["sources"]
    assert [s["source"] for s in sources] == ["orcid"]


def test_import_links_existing_paper_by_title_and_year(authed, monkeypatch):
    existing = _create(authed, title="Wing aeroelasticity: a study",
                       year=2023, doi="")
    _patch_fetch(monkeypatch, [_parsed_work(
        put=333, title="Wing aeroelasticity - a study", year=2023, doi="")])

    body = _import(authed, orcid=ORCID_ID).json()
    assert (body["created"], body["linked"]) == (0, 1)
    assert len(db.list_papers()) == 1
    assert db.list_papers()[0]["id"] == existing["id"]


def test_import_skips_ambiguous_title_matches(authed, monkeypatch):
    _create(authed, title="Duplicate title", year=2024, doi="")
    _create(authed, title="Duplicate title", year=2024, doi="")
    _patch_fetch(monkeypatch, [_parsed_work(
        put=444, title="Duplicate title", year=2024, doi="")])

    body = _import(authed, orcid=ORCID_ID).json()
    assert (body["created"], body["linked"], body["skipped"]) == (0, 0, 1)
    assert len(db.list_papers()) == 2
    assert "more than one existing paper" in body["message"]
    for paper in db.list_papers():
        assert db.get_sources(paper["id"]) == []


def test_import_never_matches_or_links_demo_papers(authed, monkeypatch):
    assert authed.post("/api/demo/load").status_code == 200
    demo = next(p for p in db.list_papers() if p["is_demo"])
    title = demo["title"].replace("DEMO - ", "", 1)
    year = demo["year"] or 2024
    db.update_paper(demo["id"], {"title": title, "year": year},
                    actor="test")
    _patch_fetch(monkeypatch, [_parsed_work(
        put=555, title=title, year=year, doi="")])

    body = _import(authed, orcid=ORCID_ID).json()
    assert (body["created"], body["linked"]) == (1, 0)

    demo_after = db.get_paper(demo["id"])
    assert demo_after["is_demo"] == 1
    assert db.get_sources(demo["id"]) == []
    real = [p for p in db.list_papers() if not p["is_demo"]]
    assert len(real) == 1 and real[0]["title"] == title
    assert [s["source"] for s in db.get_sources(real[0]["id"])] == ["orcid"]


def test_provider_failure_is_recorded_and_creates_nothing(authed, monkeypatch):
    def fail(oid):
        raise source_base.SourceError("provider returned HTTP 503")
    monkeypatch.setattr(orcid, "fetch_works", fail)

    res = _import(authed, orcid=ORCID_ID)
    assert res.status_code == 502
    assert "ORCID unavailable" in res.json()["detail"]
    assert db.list_papers() == []

    run = db.latest_orcid_import(_user(authed)["id"])
    assert run["status"] == "error"
    assert run["created"] == run["linked"] == run["total"] == 0
    assert "HTTP 503" in run["message"]


def test_orcid_rows_do_not_inflate_verified_counts(authed, monkeypatch):
    _patch_fetch(monkeypatch, [_parsed_work(
        put=666, title="ORCID-only work", year=2024,
        doi="10.1234/orcid-only")])
    assert _import(authed, orcid=ORCID_ID).json()["created"] == 1

    assert db.verified_paper_count() == 0
    portfolio = authed.get("/api/portfolio").json()
    assert portfolio["verified"]["papers_verified"] == 0
    assert portfolio["verified"]["citations_total"] is None

    # A Crossref record on the same paper is independent verification.
    paper = db.list_papers()[0]
    db.record_source(paper["id"], "crossref", paper["doi"], {
        "title": paper["title"], "citations_crossref": 4})
    assert db.verified_paper_count() == 1
    assert authed.get("/api/portfolio").json()[
        "verified"]["citations_total"] == 4

# ---------------- paid mode (ORCID public API is non-commercial) ----------------

def test_paid_mode_disables_import_before_consent_or_network(authed, monkeypatch):
    monkeypatch.setenv(orcid.PAID_MODE_ENV, "1")

    def boom(*args, **kwargs):
        raise AssertionError("ORCID must not be contacted in paid mode")
    monkeypatch.setattr(orcid, "fetch_works", boom)

    # No consent: paid mode must still win over the consent check.
    res = authed.post("/api/orcid/import", json={"orcid": ORCID_ID})
    assert res.status_code == 403
    detail = res.json()["detail"].lower()
    assert "paid pilot" in detail
    assert "non-commercial" in detail

    # Consent given: still refused, still no provider call.
    res = authed.post("/api/orcid/import", json={
        "consent": True, "orcid": ORCID_ID})
    assert res.status_code == 403
    assert db.list_papers() == []
    assert db.latest_orcid_import(_user(authed)["id"]) is None


def test_paid_mode_is_reported_in_the_portfolio(authed, monkeypatch):
    monkeypatch.delenv(orcid.PAID_MODE_ENV, raising=False)
    enabled = authed.get("/api/portfolio").json()
    assert enabled["orcid_import_enabled"] is True
    assert enabled["orcid_import_disabled_reason"] == ""

    monkeypatch.setenv(orcid.PAID_MODE_ENV, "true")
    disabled = authed.get("/api/portfolio").json()
    assert disabled["orcid_import_enabled"] is False
    assert "non-commercial" in disabled[
        "orcid_import_disabled_reason"].lower()


def test_paid_mode_keeps_the_rest_of_the_portfolio_working(authed, monkeypatch):
    _create(authed)
    monkeypatch.setenv(orcid.PAID_MODE_ENV, "1")
    portfolio = authed.get("/api/portfolio").json()
    assert portfolio["stats"]["total"] == 1
    assert portfolio["papers"][0]["title"] == "A real local paper"
    assert portfolio["orcid_import_enabled"] is False


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "on"])
def test_paid_mode_truthy_values(monkeypatch, value):
    monkeypatch.setenv(orcid.PAID_MODE_ENV, value)
    assert orcid.paid_mode() is True
    assert orcid.import_enabled() is False


@pytest.mark.parametrize("value", ["", "0", "false", "no", "off"])
def test_paid_mode_falsey_values(monkeypatch, value):
    monkeypatch.setenv(orcid.PAID_MODE_ENV, value)
    assert orcid.paid_mode() is False
    assert orcid.import_enabled() is True
