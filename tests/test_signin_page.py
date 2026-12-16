"""Sign-in page, static assets and first-run setup guard.

The page is served by FastAPI (not opened from disk), so the tests assert the
route, the asset versioning and the one-form/one-body structure that the earlier
prototype got wrong.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from research_hub import db, storage
from research_hub.app import app

PASSWORD = "correct horse battery"
SETUP_TOKEN = "one-time-demo-token"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("RH_SECRET_KEY", raising=False)
    monkeypatch.delenv("RH_SETUP_TOKEN", raising=False)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    return TestClient(app)


def test_signin_page_is_served_with_versioned_assets(client):
    page = client.get("/signin")
    assert page.status_code == 200
    assert page.headers["cache-control"] == "no-cache"
    assert page.text.count("<body") == 1
    assert page.text.count('id="loginForm"') == 1
    assert page.text.count('id="registerForm"') == 1
    assert page.text.count('id="setupForm"') == 1
    assert "/static/signin.css?v=" in page.text
    assert "/static/signin.js?v=" in page.text
    assert "/static/signin.css" not in page.text.replace("/static/signin.css?v=", "")


def test_signin_assets_are_reachable(client):
    css = client.get("/static/signin.css")
    js = client.get("/static/signin.js")
    assert css.status_code == 200
    assert js.status_code == 200
    assert "text/css" in css.headers["content-type"]
    assert "javascript" in js.headers["content-type"]
    assert "--brand" in css.text


def test_setup_token_guard(client, monkeypatch):
    state = client.get("/api/auth/state").json()
    assert state["setup_required"] is True
    assert state["setup_token_required"] is False

    monkeypatch.setenv("RH_SETUP_TOKEN", SETUP_TOKEN)
    state = client.get("/api/auth/state").json()
    assert state["setup_token_required"] is True

    payload = {"username": "owner", "password": PASSWORD,
               "display_name": "Owner"}
    assert client.post("/api/auth/setup", json=payload).status_code == 403
    assert client.post("/api/auth/setup", json=payload,
                       headers={"X-Setup-Token": "wrong"}).status_code == 403

    created = client.post("/api/auth/setup", json=payload,
                          headers={"X-Setup-Token": SETUP_TOKEN})
    assert created.status_code == 200, created.text
    assert created.json()["user"]["is_admin"] is True

    state = client.get("/api/auth/state").json()
    assert state["setup_required"] is False


def test_api_404_is_json_not_the_spa(client):
    res = client.get("/api/does-not-exist")
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/json")


def test_admin_gate_points_at_signin(client):
    res = client.get("/admin")
    assert res.status_code == 401
    assert "/signin?next=/admin" in res.text
    assert "Sign in" in res.text
