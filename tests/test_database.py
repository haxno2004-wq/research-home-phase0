from core.database import init_db, upsert_project, list_projects, record_task, recent_runs

def test_database_roundtrip():
    init_db()
    upsert_project("test_project", "Test", "Test plugin", "test")
    assert any(p.id == "test_project" for p in list_projects())
    task_id = record_task("test_project", "unit-test", "completed", "ok")
    assert task_id > 0
    assert recent_runs(1)[0]["task_name"] == "unit-test"
