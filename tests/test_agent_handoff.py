"""Tests for the multi-agent task/handoff protocol (stdlib + CLI)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "agent_handoff.py"


def run(tmp: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(tmp), *args],
        cwd=REPO,
        text=True,
        capture_output=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"command failed: {result.args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def task_spec(tmp: Path, task_id: str = "T-001", allowed: str | None = None) -> dict:
    return {
        "task_id": task_id,
        "title": "Architecture note",
        "objective": "Produce a bounded architecture note.",
        "assigned_agent": "product-architect",
        "priority": "P1",
        "dependencies": [],
        "input_documents": ["AGENTS.md"],
        "allowed_files": [allowed or f".handoff/agents/product-architect/{task_id}.md"],
        "restricted_files": [".env*", "data/documents/**", "data/*.db", "research_hub/**"],
        "deliverables": [allowed or f".handoff/agents/product-architect/{task_id}.md"],
        "acceptance_criteria": ["The note cites evidence."],
        "test_requirements": ["Run the handoff validator."],
        "status": "PLANNED",
    }


def create(tmp: Path, spec: dict) -> None:
    path = tmp / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    run(tmp, "create", "--spec", str(path))


def report(task_id: str, changed: str = "None") -> str:
    return f"""## 1. Task ID
{task_id}

## 2. Work completed
Produced the requested note.

## 3. Files inspected
`AGENTS.md`

## 4. Files changed
{changed}

## 5. Decisions made
Kept scope bounded.

## 6. Tests executed
`python scripts/agent_handoff.py check-report`

## 7. Actual test results
The report validated.

## 8. Limitations
Offline review only.

## 9. Dependencies
None.

## 10. Recommended next action
Independent review.
"""


def test_init_and_template(tmp_path: Path) -> None:
    run(tmp_path, "init")
    assert (tmp_path / ".handoff" / "tasks").is_dir()
    result = run(tmp_path, "template", "--id", "T-009")
    data = json.loads(result.stdout)
    assert data["task_id"] == "T-009"
    assert data["status"] == "PLANNED"


def test_create_and_overlap_rejected(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    assert (tmp_path / ".handoff" / "tasks" / "T-001.json").exists()
    second = task_spec(tmp_path, "T-002", allowed=".handoff/agents/product-architect/T-001.md")
    with pytest.raises(AssertionError):
        create(tmp_path, second)


def test_report_validation_and_path_enforcement(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    report_path = tmp_path / ".handoff" / "agents" / "product-architect" / "T-001.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report("T-001", "`.handoff/agents/product-architect/T-001.md`"), encoding="utf-8")
    run(tmp_path, "check-report", "--task-id", "T-001", "--report", str(report_path))
    bad = tmp_path / "bad.md"
    bad.write_text(report("T-001", "`research_hub/app.py`"), encoding="utf-8")
    result = run(tmp_path, "check-report", "--task-id", "T-001", "--report", str(bad), check=False)
    assert result.returncode != 0
    assert "restricted path" in result.stderr


def test_undotted_heading_and_control_file_are_accepted(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    report_path = tmp_path / ".handoff" / "agents" / "product-architect" / "T-001.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    text = re.sub(r"^## (\d+)\. ", r"## \1 ", report("T-001"), flags=re.MULTILINE)
    text = text.replace(
        "## 4 Files changed\nNone",
        "## 4 Files changed\n- `.handoff/agents/product-architect/T-001.md` (created). "
        "No other file was edited; `research_hub/app.py` is unchanged.",
    )
    report_path.write_text(text, encoding="utf-8")
    run(tmp_path, "check-report", "--task-id", "T-001", "--report", str(report_path))


def test_full_lifecycle_and_independence(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    run(tmp_path, "assign", "--id", "T-001", "--agent", "product-architect", "--session", "ses_test")
    run(tmp_path, "start", "--id", "T-001")

    builder = tmp_path / ".handoff" / "agents" / "product-architect" / "T-001.md"
    builder.parent.mkdir(parents=True, exist_ok=True)
    builder.write_text(report("T-001"), encoding="utf-8")
    run(tmp_path, "submit-review", "--id", "T-001", "--report", str(builder))

    # The builder cannot review its own work.
    self_review = run(
        tmp_path, "record-review", "--id", "T-001", "--reviewer", "product-architect", "--report", str(builder),
        check=False,
    )
    assert self_review.returncode != 0
    assert "builder cannot" in self_review.stderr

    review = tmp_path / ".handoff" / "reviews" / "T-001-code-reviewer.md"
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(
        report("T-001", "`.handoff/reviews/T-001-code-reviewer.md`"), encoding="utf-8"
    )
    run(tmp_path, "record-review", "--id", "T-001", "--reviewer", "code-reviewer", "--report", str(review))

    verification = tmp_path / ".handoff" / "verification" / "T-001-qa.md"
    verification.parent.mkdir(parents=True, exist_ok=True)
    verification.write_text(
        report("T-001", "`.handoff/verification/T-001-qa.md`"), encoding="utf-8"
    )
    run(tmp_path, "record-verification", "--id", "T-001", "--verifier", "qa-accessibility", "--report", str(verification))

    # Approval needs an independent approver and an evidence pointer.
    no_evidence = run(tmp_path, "approve", "--id", "T-001", check=False)
    assert no_evidence.returncode != 0
    run(tmp_path, "approve", "--id", "T-001", "--approver", "orchestrator", "--evidence", "review+verification")

    task = json.loads((tmp_path / ".handoff" / "tasks" / "T-001.json").read_text(encoding="utf-8"))
    assert task["status"] == "APPROVED"
    assert task["owner_approval"] == "PENDING"
    assert task["builder_agent"] == "product-architect"
    assert task["reviewer_agent"] == "code-reviewer"
    assert task["verifier_agent"] == "qa-accessibility"
    result = run(tmp_path, "reconcile", "--json")
    assert json.loads(result.stdout)["ready_for_owner_approval"][0]["task_id"] == "T-001"


def test_revision_resubmit_cycle(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    run(tmp_path, "assign", "--id", "T-001", "--agent", "product-architect")
    run(tmp_path, "start", "--id", "T-001")

    builder = tmp_path / ".handoff" / "agents" / "product-architect" / "T-001.md"
    builder.parent.mkdir(parents=True, exist_ok=True)
    builder.write_text(report("T-001"), encoding="utf-8")
    run(tmp_path, "submit-review", "--id", "T-001", "--report", str(builder))

    review = tmp_path / ".handoff" / "reviews" / "T-001-review.md"
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(report("T-001"), encoding="utf-8")
    run(tmp_path, "record-review", "--id", "T-001", "--reviewer", "code-reviewer", "--report", str(review), "--fail")
    task = json.loads((tmp_path / ".handoff" / "tasks" / "T-001.json").read_text(encoding="utf-8"))
    assert task["status"] == "NEEDS_REVISION"

    missing = run(
        tmp_path, "resubmit", "--id", "T-001", "--report", str(builder),
        "--reason", "corrected evidence", check=False,
    )
    assert missing.returncode != 0
    run(
        tmp_path, "resubmit", "--id", "T-001", "--report", str(builder),
        "--reason", "corrected evidence", "--evidence", ".handoff/decisions/T-001.md",
    )
    task = json.loads((tmp_path / ".handoff" / "tasks" / "T-001.json").read_text(encoding="utf-8"))
    assert task["status"] == "REVIEW"
    assert task["revision_log"][0]["reason"] == "corrected evidence"

    review2 = tmp_path / ".handoff" / "reviews" / "T-001-review-2.md"
    review2.write_text(report("T-001"), encoding="utf-8")
    run(tmp_path, "record-review", "--id", "T-001", "--reviewer", "code-reviewer", "--report", str(review2))
    task = json.loads((tmp_path / ".handoff" / "tasks" / "T-001.json").read_text(encoding="utf-8"))
    assert task["status"] == "VERIFICATION"


def test_failure_record_and_safe_retry(tmp_path: Path) -> None:
    run(tmp_path, "init")
    create(tmp_path, task_spec(tmp_path))
    run(tmp_path, "assign", "--id", "T-001", "--agent", "product-architect")
    result = run(tmp_path, "fail", "--id", "T-001", "--error", "provider unavailable", "--evidence", "run.log", check=False)
    assert result.returncode == 1
    failures = list((tmp_path / ".handoff" / "failures").glob("T-001-*.json"))
    assert len(failures) == 1
    record = json.loads(failures[0].read_text(encoding="utf-8"))
    assert record["error"] == "provider unavailable"
    assert record["previous_status"] == "ASSIGNED"

    unsafe = run(tmp_path, "retry", "--id", "T-001", "--reason", "try again", check=False)
    assert unsafe.returncode != 0
    run(tmp_path, "retry", "--id", "T-001", "--reason", "provider restored", "--safe")
    task = json.loads((tmp_path / ".handoff" / "tasks" / "T-001.json").read_text(encoding="utf-8"))
    assert task["status"] == "PLANNED"
    assert task["retry_log"][0]["safe"] is True


def test_malformed_task_is_reported(tmp_path: Path) -> None:
    run(tmp_path, "init")
    malformed = tmp_path / ".handoff" / "tasks" / "T-999.json"
    malformed.write_text('{"task_id": "T-999"}', encoding="utf-8")
    result = run(tmp_path, "validate", check=False)
    assert result.returncode != 0
    assert "T-999" in result.stdout
