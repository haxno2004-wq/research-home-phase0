import pytest

from core import database


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Every test runs against its own throwaway SQLite file.

    Without this, tests pollute (and read stale rows from) the real
    data/haxno.db used by the dashboard.
    """
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    yield
