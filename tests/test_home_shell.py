"""The Research Hub shell must actually boot the SPA.

Commit `a860510` replaced `index.html` with the owner-portal header and dropped
the `/static/app.js` include, so `/` rendered an empty shell while every API
test still passed. These tests pin the contract between the shell and
`app.js`: the script tag and every control wired at startup must exist, the
announcement banner must sit inside the app shell, and the served HTML must be
clean UTF-8.
"""

from __future__ import annotations

from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from research_hub import db, storage
from research_hub.app import STATIC_DIR, app

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


class _Shell(HTMLParser):
    """Collect IDs, duplicates and the open-element stack for each ID."""

    def __init__(self):
        super().__init__()
        self.stack: list[tuple[str, str | None]] = []
        self.ids: list[str] = []
        self.ancestors: dict[str, list[str]] = {}

    def handle_starttag(self, tag, attrs):
        element_id = dict(attrs).get("id")
        if element_id:
            self.ids.append(element_id)
            self.ancestors[element_id] = [
                ancestor for _tag, ancestor in self.stack if ancestor
            ]
        if tag not in VOID_ELEMENTS:
            self.stack.append((tag, element_id))

    def handle_endtag(self, tag):
        if tag in VOID_ELEMENTS:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("RH_SECRET_KEY", raising=False)
    monkeypatch.delenv("RH_SETUP_TOKEN", raising=False)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "research.db")
    monkeypatch.setattr(storage, "DOCS_DIR", tmp_path / "docs")
    db.init_db()
    return TestClient(app)


# Unconditionally dereferenced by app.js while the page boots. Dropping any of
# these reproduces a dead home page even though every API test still passes.
WIRED_IDS = (
    "appShell", "masthead", "navToggle", "topnav",
    "themeToggle", "themeIcon", "globalSearchForm", "globalSearchInput",
    "addPaperBtn", "searchToggle", "notifBtn", "mailBtn", "settingsBtn",
    "profileBtn", "profileMenu", "profileMenuSettings", "adminMenuLink",
    "commandCenterLink", "logoutBtn", "view", "pageTitle", "toastHost",
    "authView", "announceBanner", "modalHost", "demoBanner", "demoClearTop",
)


def test_home_page_boots_the_spa(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "/static/app.js?v=" in page.text
    assert 'id="view"' in page.text
    for element_id in WIRED_IDS:
        assert f'id="{element_id}"' in page.text, element_id


def test_home_shell_source_keeps_the_script_tag():
    raw = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert 'src="/static/app.js"' in raw
    assert "127.0.0.1" not in raw
    assert "/admin/command-center" in raw


def test_home_page_has_no_duplicate_ids(client):
    shell = _Shell()
    shell.feed(client.get("/").text)
    assert len(shell.ids) == len(set(shell.ids))


def test_announcement_banner_sits_inside_the_shell(client):
    page = client.get("/")
    shell = _Shell()
    shell.feed(page.text)
    assert "appShell" in shell.ancestors["announceBanner"]
    assert page.text.index('id="announceBanner"') < page.text.index('id="demoBanner"')


def test_home_page_has_no_mojibake(client):
    page = client.get("/")
    assert "charset=utf-8" in page.headers["content-type"].lower()
    for marker in ("Ã", "â€", "Â", "\ufffd"):
        assert marker not in page.text, marker


def test_app_js_is_served(client):
    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "javascript" in js.headers["content-type"]
    assert len(js.text) > 10000
