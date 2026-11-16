"""Research Hub tests: storage layer + API, including the no-fake-content
guarantees (demo data is flagged; status history always recorded)."""
import pytest
from fastapi.testclient import TestClient

from research_hub import db
from research_hub.app import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    db.init_db()
    return TestClient(app)


def _create(client, **overrides):
    payload = {"title": "A test paper on wing aeroelasticity", "authors": "T. Tester"}
    payload.update(overrides)
    res = client.post("/api/papers", json=payload)
    assert res.status_code == 200
    return res.json()


def test_create_and_read_paper(client):
    paper = _create(client)
    assert paper["status"] == "idea"
    fetched = client.get(f"/api/papers/{paper['id']}").json()
    assert fetched["title"] == paper["title"]
    types = [e["event_type"] for e in fetched["events"]]
    assert types == ["created"]
    assert fetched["events"][0]["actor"] == "local_user"
    assert fetched["events"][0]["created_at"]  # timestamp recorded


def test_title_required(client):
    res = client.post("/api/papers", json={"title": "   "})
    assert res.status_code == 422


def test_status_change_records_full_history(client):
    paper = _create(client)
    res = client.post(f"/api/papers/{paper['id']}/status",
                      json={"status": "submitted", "note": "via EM portal"})
    assert res.status_code == 200
    events = client.get(f"/api/papers/{paper['id']}").json()["events"]
    change = next(e for e in events if e["event_type"] == "status_change")
    assert change["from_status"] == "idea"
    assert change["to_status"] == "submitted"
    assert change["note"] == "via EM portal"
    assert change["actor"] == "local_user"
    # same-status change rejected
    dup = client.post(f"/api/papers/{paper['id']}/status", json={"status": "submitted"})
    assert dup.status_code == 422


def test_invalid_status_rejected(client):
    paper = _create(client)
    res = client.post(f"/api/papers/{paper['id']}/status", json={"status": "nonsense"})
    assert res.status_code == 422


def test_update_details_records_event_and_blocks_status_field(client):
    paper = _create(client)
    res = client.patch(f"/api/papers/{paper['id']}", json={"title": "Renamed", "status": "published"})
    assert res.status_code == 200
    fetched = res.json()
    assert fetched["title"] == "Renamed"
    assert fetched["status"] == "idea"  # status can only change via /status endpoint
    updates = [e for e in fetched["events"] if e["event_type"] == "update"]
    assert updates and "title" in updates[0]["note"]


def test_summary_buckets_and_activity(client):
    _create(client)
    _create(client, title="Second paper")
    client.post("/api/papers", json={"title": "Third", "status": "published"})
    s = client.get("/api/summary").json()
    assert s["total_papers"] == 3
    assert s["buckets"]["preparing"] == 2
    assert s["buckets"]["published"] == 1
    assert s["recent_activity"]


def test_papers_filter_and_search(client):
    _create(client)
    _create(client, title="Journal-format study", authors="X. Y", doi="10.1/x")
    assert len(client.get("/api/papers?q=journal").json()) == 1
    assert client.get("/api/papers?status=published").json() == []


def test_delete_paper(client):
    paper = _create(client)
    assert client.delete(f"/api/papers/{paper['id']}").json()["deleted"] is True
    assert client.get(f"/api/papers/{paper['id']}").status_code == 404
    assert client.get("/api/papers").json() == []


def test_demo_data_is_flagged_and_isolated(client):
    paper = _create(client)  # a real record
    loaded = client.post("/api/demo/load").json()["loaded"]
    assert loaded == len(db._demo_rows())
    papers = client.get("/api/papers").json()
    demo = [p for p in papers if p["is_demo"]]
    assert len(demo) == loaded
    assert all(p["title"].startswith("DEMO") for p in demo)
    assert client.get("/api/summary").json()["has_demo"] is True
    # clearing demo rows must never touch real records
    cleared = client.post("/api/demo/clear").json()["cleared"]
    assert cleared == loaded
    remaining = client.get("/api/papers").json()
    assert [p["id"] for p in remaining] == [paper["id"]]


def test_demo_status_deadlines_appear_in_summary(client):
    client.post("/api/demo/load")
    s = client.get("/api/summary").json()
    assert any(d["revision_deadline"] for d in s["upcoming_deadlines"])
