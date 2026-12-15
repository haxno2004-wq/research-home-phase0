#!/usr/bin/env python3
"""Task contracts, handoff validation and lifecycle state for multi-agent work.

This is intentionally stdlib-only. Runtime state lives under ``.handoff/``; one JSON
file per task prevents concurrent workers from overwriting a shared board.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / ".handoff"
TASKS = HANDOFF / "tasks"
REVIEWS = HANDOFF / "reviews"
VERIFICATION = HANDOFF / "verification"
FAILURES = HANDOFF / "failures"
DECISIONS = HANDOFF / "decisions"
AGENTS = HANDOFF / "agents"

STATUSES = (
    "PLANNED",
    "ASSIGNED",
    "IN_PROGRESS",
    "REVIEW",
    "VERIFICATION",
    "APPROVED",
    "BLOCKED",
    "FAILED",
    "NEEDS_REVISION",
    "CANCELLED",
)
ACTIVE_STATUSES = {
    "PLANNED",
    "ASSIGNED",
    "IN_PROGRESS",
    "REVIEW",
    "VERIFICATION",
    "BLOCKED",
    "NEEDS_REVISION",
}
TERMINAL_STATUSES = {"APPROVED", "FAILED", "CANCELLED"}
PRIORITIES = {"P0", "P1", "P2", "P3"}

TASK_ID_RE = re.compile(r"^T-[A-Za-z0-9][A-Za-z0-9-]*$")
TASK_FIELDS = (
    "task_id",
    "title",
    "objective",
    "assigned_agent",
    "priority",
    "dependencies",
    "input_documents",
    "allowed_files",
    "restricted_files",
    "deliverables",
    "acceptance_criteria",
    "test_requirements",
    "status",
)
REPORT_HEADINGS = (
    "Task ID",
    "Work completed",
    "Files inspected",
    "Files changed",
    "Decisions made",
    "Tests executed",
    "Actual test results",
    "Limitations",
    "Dependencies",
    "Recommended next action",
)
REPORT_HEADING_RE = re.compile(r"^##\s+(10|[1-9])\.?\s+(.+?)\s*$", re.MULTILINE)
PATH_RE = re.compile(r"`([^`\n]+)`")


class HandoffError(RuntimeError):
    """A task or report violates the protocol."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def task_path(task_id: str) -> Path:
    return TASKS / f"{task_id}.json"


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HandoffError(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise HandoffError(f"invalid JSON in {path}: {exc}") from exc


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_task(task_id: str) -> dict[str, Any]:
    if not TASK_ID_RE.match(task_id):
        raise HandoffError(f"invalid task id: {task_id!r}")
    task = load_json(task_path(task_id))
    if task.get("task_id") != task_id:
        raise HandoffError(f"task id mismatch in {task_path(task_id)}")
    return task


def save_task(task: dict[str, Any]) -> None:
    task["updated_at"] = now()
    write_json(task_path(task["task_id"]), task)


def nonempty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"{field} must be a non-empty string")
    return value.strip()


def string_list(value: Any, field: str, *, allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise HandoffError(f"{field} must be a list of non-empty strings")
    if not allow_empty and not value:
        raise HandoffError(f"{field} must not be empty")
    return [item.strip() for item in value]


def validate_task(task: dict[str, Any], *, require_planned: bool = False) -> dict[str, Any]:
    if not isinstance(task, dict):
        raise HandoffError("task must be a JSON object")
    missing = [field for field in TASK_FIELDS if field not in task]
    if missing:
        raise HandoffError(f"missing task fields: {', '.join(missing)}")
    nonempty_string(task["task_id"], "task_id")
    if not TASK_ID_RE.match(task["task_id"]):
        raise HandoffError("task_id must look like T-001")
    nonempty_string(task["title"], "title")
    nonempty_string(task["objective"], "objective")
    nonempty_string(task["assigned_agent"], "assigned_agent")
    if task["priority"] not in PRIORITIES:
        raise HandoffError(f"priority must be one of {sorted(PRIORITIES)}")
    string_list(task["dependencies"], "dependencies", allow_empty=True)
    for field in (
        "input_documents",
        "allowed_files",
        "restricted_files",
        "deliverables",
        "acceptance_criteria",
        "test_requirements",
    ):
        string_list(task[field], field)
    if task["status"] not in STATUSES:
        raise HandoffError(f"status must be one of {sorted(STATUSES)}")
    if require_planned and task["status"] != "PLANNED":
        raise HandoffError("new tasks must start in PLANNED")
    if task["status"] != "PLANNED" and "created_at" not in task:
        raise HandoffError("non-PLANNED task is missing created_at")
    return task


def normalize_pattern(value: str) -> str:
    return value.replace("\\", "/").strip().lstrip("./")


def patterns_overlap(left: str, right: str) -> bool:
    left, right = normalize_pattern(left), normalize_pattern(right)
    if left == right:
        return True
    left_root = left[:-3] if left.endswith("/**") else left
    right_root = right[:-3] if right.endswith("/**") else right
    if left_root == right_root:
        return True
    if left.endswith("/**") and right.startswith(left_root.rstrip("/") + "/"):
        return True
    if right.endswith("/**") and left.startswith(right_root.rstrip("/") + "/"):
        return True
    if ("*" in left or "*" in right) and fnmatch.fnmatch(left, right):
        return True
    if ("*" in left or "*" in right) and fnmatch.fnmatch(right, left):
        return True
    return False


def active_tasks(exclude: str | None = None) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    if not TASKS.exists():
        return tasks
    for path in sorted(TASKS.glob("T-*.json")):
        try:
            task = load_json(path)
        except HandoffError:
            continue
        if task.get("task_id") == exclude:
            continue
        if task.get("status") in ACTIVE_STATUSES:
            tasks.append(task)
    return tasks


def check_overlap(task: dict[str, Any], *, allow_overlap: bool = False) -> None:
    if allow_overlap:
        return
    own_files = task["allowed_files"]
    for other in active_tasks(exclude=task["task_id"]):
        for left in own_files:
            for right in other["allowed_files"]:
                if patterns_overlap(left, right):
                    raise HandoffError(
                        f"allowed path overlap: {task['task_id']} {left!r} with "
                        f"{other['task_id']} {right!r} ({other['assigned_agent']})"
                    )


def check_dependencies(task: dict[str, Any]) -> None:
    for dep_id in task["dependencies"]:
        if not task_path(dep_id).exists():
            raise HandoffError(f"{task['task_id']} depends on missing task {dep_id}")
        dep = load_task(dep_id)
        if dep.get("status") not in {"APPROVED"}:
            raise HandoffError(
                f"{task['task_id']} depends on {dep_id}, currently {dep.get('status')}; "
                "a dependency must be APPROVED before work starts"
            )


def parse_report(text: str) -> dict[str, str]:
    matches = list(REPORT_HEADING_RE.finditer(text))
    found: dict[str, str] = {}
    for index, match in enumerate(matches):
        number = int(match.group(1))
        title = match.group(2).strip()
        if not (1 <= number <= 10):
            continue
        if number != len(found) + 1:
            raise HandoffError(f"report headings must be numbered 1..10 in order; saw {number} for {title!r}")
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        if not body:
            raise HandoffError(f"report section {number} ({title}) is empty")
        found[title] = body
    missing = [heading for heading in REPORT_HEADINGS if heading not in found]
    if missing:
        raise HandoffError(f"report missing required heading(s): {', '.join(missing)}")
    extra = [heading for heading in found if heading not in REPORT_HEADINGS]
    if extra:
        raise HandoffError(f"report has unexpected heading(s): {', '.join(extra)}")
    return found


def matches_pattern(path_value: str, pattern: str) -> bool:
    path_value, pattern = normalize_pattern(path_value), normalize_pattern(pattern)
    if path_value == pattern:
        return True
    if pattern.endswith("/**"):
        return path_value.startswith(pattern[:-3].rstrip("/") + "/")
    if "*" in pattern or "?" in pattern or "[" in pattern:
        return fnmatch.fnmatch(path_value, pattern)
    return False


def validate_report_files(
    task: dict[str, Any], changed_body: str, report_path: Path | None = None
) -> None:
    if re.search(r"\bnone\b", changed_body, re.IGNORECASE) and not PATH_RE.search(changed_body):
        return
    allowed, restricted = list(task["allowed_files"]), task["restricted_files"]
    # A reviewer or verifier writes a report outside the builder's allowed_files.
    # Its own report path is a legitimate change; restricted paths are still denied.
    if report_path is not None:
        try:
            own = report_path.resolve().relative_to(ROOT).as_posix()
        except ValueError:
            own = None
        if own:
            allowed.append(own)
    negative = re.compile(
        r"\b(unmodified|not touched|unchanged|no other file|no files changed|no code|"
        r"no tests|no schema|no config|not read|not modified|not changed|original|none)\b",
        re.IGNORECASE,
    )
    # A report often says "this report was created; .env was not read". Split into
    # sentences so the negative control sentence is ignored without hiding a real claim
    # in the same paragraph.
    for line in changed_body.splitlines():
        for sentence in re.split(r"(?<=[.;])\s+", line):
            if not sentence.strip() or negative.search(sentence):
                continue
            paths = [value.strip() for value in PATH_RE.findall(sentence)]
            paths = [
                value for value in paths
                if not value.lower().startswith(("sha-256", "http://", "https://"))
            ]
            for value in paths:
                if any(matches_pattern(value, pattern) for pattern in restricted):
                    raise HandoffError(f"report claims a restricted path: {value}")
                if not any(matches_pattern(value, pattern) for pattern in allowed):
                    raise HandoffError(f"report claims a path outside allowed_files: {value}")


def validate_report(task: dict[str, Any], report_path: Path, *, strict_files: bool = True) -> dict[str, str]:
    try:
        text = report_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise HandoffError(f"missing report: {report_path}") from exc
    sections = parse_report(text)
    task_id_body = sections["Task ID"]
    if not re.search(rf"\b{re.escape(task['task_id'])}\b", task_id_body):
        raise HandoffError(f"report Task ID does not contain {task['task_id']}")
    if strict_files:
        validate_report_files(task, sections["Files changed"], report_path)
    return sections


def transition(
    task: dict[str, Any],
    target: str,
    *,
    action: str,
    by: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if target not in STATUSES:
        raise HandoffError(f"unknown status {target}")
    previous = task["status"]
    task.setdefault("history", []).append(
        {
            "at": now(),
            "action": action,
            "from": previous,
            "to": target,
            "by": by,
            "details": details or {},
        }
    )
    task["status"] = target
    return task


def require_status(task: dict[str, Any], expected: set[str]) -> None:
    if task["status"] not in expected:
        raise HandoffError(
            f"{task['task_id']} is {task['status']}; expected one of {', '.join(sorted(expected))}"
        )


def cmd_init(args: argparse.Namespace) -> int:
    for directory in (TASKS, REVIEWS, VERIFICATION, FAILURES, DECISIONS, AGENTS):
        directory.mkdir(parents=True, exist_ok=True)
    readme = HANDOFF / "README.md"
    if not readme.exists() or args.force:
        readme.write_text(
            "# Handoff runtime\n\n"
            "This directory is git-ignored runtime state. Every task is one JSON file under\n"
            "`tasks/`; reports live under `agents/`, `reviews/`, `verification/` and\n"
            "`failures/`. Do not create a shared mutable task board.\n\n"
            "Use `python scripts/agent_handoff.py --help` for lifecycle commands.\n",
            encoding="utf-8",
        )
    print(f"initialized {HANDOFF}")
    return 0


def cmd_template(args: argparse.Namespace) -> int:
    task_id = args.id or "T-001"
    template = {
        "task_id": task_id,
        "title": "Short task title",
        "objective": "What outcome this task must produce.",
        "assigned_agent": "product-architect",
        "priority": "P1",
        "dependencies": [],
        "input_documents": ["AGENTS.md", "docs/..."],
        "allowed_files": [f".handoff/agents/product-architect/{task_id}.md"],
        "restricted_files": [".env*", "data/documents/**", "data/*.db", "research_hub/**"],
        "deliverables": [f".handoff/agents/product-architect/{task_id}.md"],
        "acceptance_criteria": ["The deliverable answers the objective with file:line evidence."],
        "test_requirements": ["Validate the handoff report with scripts/agent_handoff.py."],
        "status": "PLANNED",
    }
    print(json.dumps(template, indent=2, ensure_ascii=False))
    return 0


def cmd_create(args: argparse.Namespace) -> int:
    spec = load_json(Path(args.spec).expanduser().resolve())
    task = validate_task(spec, require_planned=True)
    if task_path(task["task_id"]).exists():
        raise HandoffError(f"task already exists: {task['task_id']}")
    check_overlap(task, allow_overlap=args.allow_overlap)
    task["created_at"] = now()
    task["updated_at"] = task["created_at"]
    task["history"] = [
        {"at": task["created_at"], "action": "create", "from": None, "to": "PLANNED", "by": "orchestrator"}
    ]
    task["builder_agent"] = None
    task["reviewer_agent"] = None
    task["verifier_agent"] = None
    task["verification_passed"] = False
    task["owner_approval"] = "PENDING"
    save_task(task)
    print(f"created {task['task_id']} ({task['status']}) for {task['assigned_agent']}")
    return 0


def cmd_assign(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"PLANNED", "BLOCKED", "FAILED", "NEEDS_REVISION"})
    if task["status"] == "NEEDS_REVISION":
        raise HandoffError("use retry or start after a revision handoff; assignment is already owned")
    if args.agent != task["assigned_agent"]:
        raise HandoffError(
            f"assigned agent mismatch: task says {task['assigned_agent']}, command says {args.agent}"
        )
    if task["dependencies"]:
        check_dependencies(task)
    details = {"agent": args.agent, "session": args.session}
    transition(task, "ASSIGNED", action="assign", by="orchestrator", details=details)
    if args.session:
        task["session_id"] = args.session
    save_task(task)
    print(f"assigned {task['task_id']} to {args.agent}")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"ASSIGNED"})
    transition(task, "IN_PROGRESS", action="start", by=task["assigned_agent"])
    if args.session:
        task["session_id"] = args.session
    save_task(task)
    print(f"started {task['task_id']}")
    return 0


def cmd_record_session(args: argparse.Namespace) -> int:
    """Attach the actual child session id without changing lifecycle state."""
    task = load_task(args.id)
    require_status(task, ACTIVE_STATUSES)
    task["session_id"] = nonempty_string(args.session, "session")
    task.setdefault("history", []).append(
        {
            "at": now(),
            "action": "record-session",
            "from": task["status"],
            "to": task["status"],
            "by": args.by,
            "details": {"session_id": task["session_id"]},
        }
    )
    save_task(task)
    print(f"recorded session {task['session_id']} for {task['task_id']}")
    return 0


def cmd_submit_review(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"IN_PROGRESS"})
    report = Path(args.report).expanduser().resolve()
    validate_report(task, report)
    task["builder_agent"] = task["assigned_agent"]
    task["builder_report"] = str(report.relative_to(ROOT)) if report.is_relative_to(ROOT) else str(report)
    task["builder_report_sha256"] = __import__("hashlib").sha256(report.read_bytes()).hexdigest()
    transition(
        task,
        "REVIEW",
        action="submit-review",
        by=task["assigned_agent"],
        details={"report": task["builder_report"]},
    )
    save_task(task)
    print(f"{task['task_id']} submitted for independent review")
    return 0


def cmd_record_review(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"REVIEW"})
    if task.get("builder_agent") == args.reviewer:
        raise HandoffError("the builder cannot be the independent reviewer")
    report = Path(args.report).expanduser().resolve()
    validate_report(task, report)
    task["reviewer_agent"] = args.reviewer
    task["review_report"] = str(report.relative_to(ROOT)) if report.is_relative_to(ROOT) else str(report)
    task["review_report_sha256"] = __import__("hashlib").sha256(report.read_bytes()).hexdigest()
    if args.fail:
        transition(
            task,
            "NEEDS_REVISION",
            action="record-review",
            by=args.reviewer,
            details={"report": task["review_report"], "result": "findings"},
        )
        print(f"{task['task_id']} needs revision")
    else:
        transition(
            task,
            "VERIFICATION",
            action="record-review",
            by=args.reviewer,
            details={"report": task["review_report"], "result": "pass"},
        )
        print(f"{task['task_id']} passed independent review; ready for verification")
    save_task(task)
    return 0


def cmd_resubmit(args: argparse.Namespace) -> int:
    """NEEDS_REVISION -> REVIEW after the builder/evidence owner records a revision."""
    task = load_task(args.id)
    require_status(task, {"NEEDS_REVISION"})
    report = Path(args.report).expanduser().resolve()
    validate_report(task, report)
    evidence = nonempty_string(args.evidence, "evidence")
    task.setdefault("revision_log", []).append(
        {
            "at": now(),
            "reason": nonempty_string(args.reason, "reason"),
            "evidence": evidence,
            "report": str(report.relative_to(ROOT)) if report.is_relative_to(ROOT) else str(report),
        }
    )
    transition(
        task,
        "REVIEW",
        action="resubmit-revision",
        by=args.by,
        details={"reason": args.reason, "evidence": evidence},
    )
    save_task(task)
    print(f"{task['task_id']} resubmitted for review after revision")
    return 0


def cmd_record_verification(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"VERIFICATION"})
    if args.verifier in {task.get("builder_agent"), task.get("reviewer_agent")}:
        raise HandoffError("the verifier must differ from both the builder and the reviewer")
    report = Path(args.report).expanduser().resolve()
    validate_report(task, report)
    task["verifier_agent"] = args.verifier
    task["verification_report"] = str(report.relative_to(ROOT)) if report.is_relative_to(ROOT) else str(report)
    task["verification_report_sha256"] = __import__("hashlib").sha256(report.read_bytes()).hexdigest()
    task["verification_passed"] = not args.fail
    if args.fail:
        transition(
            task,
            "NEEDS_REVISION",
            action="record-verification",
            by=args.verifier,
            details={"report": task["verification_report"], "result": "failed"},
        )
        print(f"{task['task_id']} failed verification")
    else:
        # Stay in VERIFICATION until the orchestrator checks the evidence.
        task.setdefault("history", []).append(
            {
                "at": now(),
                "action": "verification-pass",
                "from": "VERIFICATION",
                "to": "VERIFICATION",
                "by": args.verifier,
                "details": {"report": task["verification_report"]},
            }
        )
        print(f"{task['task_id']} passed verification; awaiting orchestrator approval")
    save_task(task)
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"VERIFICATION"})
    if not task.get("verification_passed"):
        raise HandoffError("cannot approve without a passed verification report")
    if args.approver in {task.get("builder_agent"), task.get("reviewer_agent"), task.get("verifier_agent")}:
        raise HandoffError("the approver must be independent of builder, reviewer and verifier")
    if not args.evidence:
        raise HandoffError("approval requires --evidence pointing at the checked artefacts")
    task["approver"] = args.approver
    task["approval_evidence"] = args.evidence
    task["owner_approval"] = "PENDING"
    transition(
        task,
        "APPROVED",
        action="workflow-approve",
        by=args.approver,
        details={"evidence": args.evidence, "owner_approval": "PENDING"},
    )
    save_task(task)
    print(f"{task['task_id']} workflow-approved; owner approval remains pending")
    return 0


def cmd_block(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"PLANNED", "ASSIGNED", "IN_PROGRESS", "REVIEW", "VERIFICATION"})
    task["blocked_reason"] = nonempty_string(args.reason, "reason")
    transition(task, "BLOCKED", action="block", by=args.by, details={"reason": task["blocked_reason"]})
    save_task(task)
    print(f"{task['task_id']} BLOCKED: {task['blocked_reason']}")
    return 0


def cmd_fail(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, ACTIVE_STATUSES)
    task["failure_reason"] = nonempty_string(args.error, "error")
    record = {
        "task_id": task["task_id"],
        "recorded_at": now(),
        "error": task["failure_reason"],
        "evidence": args.evidence,
        "previous_status": task["status"],
        "attempt": task.get("attempts", 0) + 1,
        "preserved_outputs": task.get("deliverables", []),
        "allowed_files": task.get("allowed_files", []),
    }
    stamp = now().replace(":", "").replace("+0000", "Z")
    failure_path = FAILURES / f"{task['task_id']}-{stamp}.json"
    write_json(failure_path, record)
    task["failure_record"] = str(failure_path.relative_to(ROOT))
    task["attempts"] = record["attempt"]
    transition(task, "FAILED", action="fail", by=args.by, details={"evidence": args.evidence})
    save_task(task)
    print(f"{task['task_id']} FAILED; record preserved at {failure_path}")
    return 1


def cmd_retry(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, {"FAILED", "BLOCKED"})
    if not args.safe:
        raise HandoffError("retry requires --safe; confirm completed output will not be overwritten")
    task.setdefault("retry_log", []).append(
        {
            "at": now(),
            "from": task["status"],
            "reason": nonempty_string(args.reason, "reason"),
            "safe": True,
            "previous_failure_record": task.get("failure_record"),
        }
    )
    transition(task, "PLANNED", action="retry", by=args.by, details={"reason": args.reason, "safe": True})
    save_task(task)
    print(f"{task['task_id']} returned to PLANNED for a safe retry")
    return 0


def cmd_cancel(args: argparse.Namespace) -> int:
    task = load_task(args.id)
    require_status(task, ACTIVE_STATUSES)
    task["cancel_reason"] = nonempty_string(args.reason, "reason")
    transition(task, "CANCELLED", action="cancel", by=args.by, details={"reason": task["cancel_reason"]})
    save_task(task)
    print(f"{task['task_id']} CANCELLED")
    return 0


def task_summary(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": task.get("task_id"),
        "title": task.get("title"),
        "agent": task.get("assigned_agent"),
        "status": task.get("status"),
        "priority": task.get("priority"),
        "verification_passed": task.get("verification_passed", False),
        "owner_approval": task.get("owner_approval", "PENDING"),
        "evidence": task.get("verification_report") or task.get("builder_report"),
        "limitations": task.get("limitations"),
    }


def all_tasks() -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    if not TASKS.exists():
        return tasks
    for path in sorted(TASKS.glob("T-*.json")):
        try:
            tasks.append(load_json(path))
        except HandoffError as exc:
            tasks.append({"task_id": path.stem, "status": "INVALID", "error": str(exc)})
    return tasks


def cmd_status(args: argparse.Namespace) -> int:
    tasks = all_tasks()
    summaries = [task_summary(task) for task in tasks]
    if args.json:
        print(json.dumps(summaries, indent=2, ensure_ascii=False))
        return 0
    if not summaries:
        print("no tasks")
        return 0
    for item in summaries:
        print(
            f"{item['task_id']:8} {item['status']:15} {item['agent'] or '-':24} "
            f"{item['priority']:3} {item['title'] or ''}"
        )
    return 0


def cmd_reconcile(args: argparse.Namespace) -> int:
    tasks = all_tasks()
    counts: dict[str, int] = {}
    for task in tasks:
        counts[task.get("status", "INVALID")] = counts.get(task.get("status", "INVALID"), 0) + 1
    ready = [
        task_summary(task)
        for task in tasks
        if task.get("status") == "APPROVED"
        and task.get("verification_passed")
        and task.get("owner_approval") == "PENDING"
    ]
    awaiting = [
        task_summary(task)
        for task in tasks
        if task.get("status") == "VERIFICATION" and task.get("verification_passed")
    ]
    blocked = [task_summary(task) for task in tasks if task.get("status") == "BLOCKED"]
    failed = [task_summary(task) for task in tasks if task.get("status") == "FAILED"]
    revision = [task_summary(task) for task in tasks if task.get("status") == "NEEDS_REVISION"]
    result = {
        "generated_at": now(),
        "counts": counts,
        "ready_for_owner_approval": ready,
        "awaiting_orchestrator_approval": awaiting,
        "blocked": blocked,
        "failed": failed,
        "needs_revision": revision,
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"reconciled {len(tasks)} task(s) at {result['generated_at']}")
        print("counts:", ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
        print(f"ready for owner approval: {len(ready)}")
        for item in ready:
            print(f"  {item['task_id']} {item['title']} -> {item['evidence']}")
        print(f"awaiting orchestrator approval: {len(awaiting)}")
        for item in awaiting:
            print(f"  {item['task_id']} {item['title']}")
        if blocked:
            print("blocked:", ", ".join(item["task_id"] for item in blocked))
        if failed:
            print("failed:", ", ".join(item["task_id"] for item in failed))
        if revision:
            print("needs revision:", ", ".join(item["task_id"] for item in revision))
    return 0


def cmd_check_report(args: argparse.Namespace) -> int:
    task = load_task(args.task_id)
    sections = validate_report(task, Path(args.report).expanduser().resolve())
    print(f"{task['task_id']}: report valid ({len(sections)} sections)")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    errors: list[str] = []
    for task in all_tasks():
        if task.get("status") == "INVALID":
            errors.append(f"{task['task_id']}: {task.get('error')}")
            continue
        try:
            validate_task(task)
        except HandoffError as exc:
            errors.append(f"{task.get('task_id', '?')}: {exc}")
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors}, indent=2, ensure_ascii=False))
    else:
        print("valid" if not errors else "\n".join(errors))
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="project root (defaults to the script parent)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create runtime directories and README")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("template", help="print a task template")
    p.add_argument("--id", help="task id to place in the template")
    p.set_defaults(func=cmd_template)

    p = sub.add_parser("create", help="validate a task spec and create it in PLANNED")
    p.add_argument("--spec", required=True)
    p.add_argument("--allow-overlap", action="store_true", help="only for a deliberate shared/read-only contract")
    p.set_defaults(func=cmd_create)

    p = sub.add_parser("assign", help="PLANNED -> ASSIGNED")
    p.add_argument("--id", required=True)
    p.add_argument("--agent", required=True)
    p.add_argument("--session")
    p.set_defaults(func=cmd_assign)

    p = sub.add_parser("start", help="ASSIGNED -> IN_PROGRESS")
    p.add_argument("--id", required=True)
    p.add_argument("--session")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("record-session", help="attach a child session id without changing state")
    p.add_argument("--id", required=True)
    p.add_argument("--session", required=True)
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_record_session)

    p = sub.add_parser("submit-review", help="IN_PROGRESS -> REVIEW after validating the builder report")
    p.add_argument("--id", required=True)
    p.add_argument("--report", required=True)
    p.set_defaults(func=cmd_submit_review)

    p = sub.add_parser("record-review", help="REVIEW -> VERIFICATION or NEEDS_REVISION")
    p.add_argument("--id", required=True)
    p.add_argument("--reviewer", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--fail", action="store_true", help="record findings instead of passing")
    p.set_defaults(func=cmd_record_review)

    p = sub.add_parser("resubmit", help="NEEDS_REVISION -> REVIEW after a recorded revision")
    p.add_argument("--id", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_resubmit)

    p = sub.add_parser("record-verification", help="record verification evidence")
    p.add_argument("--id", required=True)
    p.add_argument("--verifier", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--fail", action="store_true", help="record failed verification")
    p.set_defaults(func=cmd_record_verification)

    p = sub.add_parser("approve", help="VERIFICATION -> APPROVED after orchestrator evidence check")
    p.add_argument("--id", required=True)
    p.add_argument("--approver", default="orchestrator")
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("block", help="mark a task BLOCKED with a reason")
    p.add_argument("--id", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_block)

    p = sub.add_parser("fail", help="mark FAILED and write a timestamped failure record")
    p.add_argument("--id", required=True)
    p.add_argument("--error", required=True)
    p.add_argument("--evidence")
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_fail)

    p = sub.add_parser("retry", help="return a failed/blocked task to PLANNED after a safe-retry decision")
    p.add_argument("--id", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--safe", action="store_true")
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_retry)

    p = sub.add_parser("cancel", help="cancel an active task")
    p.add_argument("--id", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--by", default="orchestrator")
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("status", help="show task states")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("reconcile", help="show ready, blocked, failed and revision work")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_reconcile)

    p = sub.add_parser("validate", help="validate every task JSON")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("check-report", help="validate a ten-section handoff report")
    p.add_argument("--task-id", required=True)
    p.add_argument("--report", required=True)
    p.set_defaults(func=cmd_check_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    global ROOT, HANDOFF, TASKS, REVIEWS, VERIFICATION, FAILURES, DECISIONS, AGENTS
    if args.root:
        ROOT = Path(args.root).expanduser().resolve()
        HANDOFF = ROOT / ".handoff"
        TASKS = HANDOFF / "tasks"
        REVIEWS = HANDOFF / "reviews"
        VERIFICATION = HANDOFF / "verification"
        FAILURES = HANDOFF / "failures"
        DECISIONS = HANDOFF / "decisions"
        AGENTS = HANDOFF / "agents"
    try:
        return args.func(args)
    except HandoffError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
