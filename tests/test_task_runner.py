import pytest

from core.task_runner import run_project_task, run_module
from core.database import recent_runs


def test_run_success_records_task_and_result():
    result = run_project_task("income", "unit-test-job", {"idea": "test"})
    assert result["ok"] is True
    last = recent_runs(1)[0]
    assert last["module_id"] == "income"
    assert last["task_name"] == "unit-test-job"
    assert last["status"] == "success"


def test_unknown_module_raises():
    with pytest.raises(ValueError):
        run_project_task("not-a-module", "job", {})


def test_module_error_is_recorded_not_raised():
    result = run_project_task("trading", "bad-csv", {"csv_path": "Z:/missing.csv"})
    assert result["ok"] is False
    last = recent_runs(1)[0]
    assert last["status"] == "error"


def test_run_module_backcompat_wrapper():
    result = run_module("content", {"topic": "x"})
    assert result["ok"] is True
