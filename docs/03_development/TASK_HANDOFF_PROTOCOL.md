# Task and Handoff Protocol

**Version:** Phase 0.5  
**Tool:** `scripts/agent_handoff.py` (stdlib only)  
**Store:** project-level `.handoff/` (git-ignored runtime state)

## 1. One task = one JSON contract

A worker never edits a shared task board. The orchestrator creates one file per task:

```text
.handoff/tasks/T-101.json
```

Required fields:

| Field | Meaning |
|---|---|
| `task_id` | Stable ID, `T-###` or a documented suffix |
| `title` | Short human label |
| `objective` | The outcome, not a vague role |
| `assigned_agent` | Exactly one agent ID from `.opencode/agents/` |
| `priority` | `P0`, `P1`, `P2`, `P3` |
| `dependencies` | Task IDs that must be APPROVED before work starts |
| `input_documents` | Files the agent must read (paths, not pasted private data) |
| `allowed_files` | Paths/directories the agent may edit |
| `restricted_files` | Paths the agent must not edit or claim (reading them is allowed unless a separate instruction denies it) |
| `deliverables` | Expected artefacts, usually one handoff report plus code |
| `acceptance_criteria` | Observable conditions for acceptance |
| `test_requirements` | Exact checks/tests the task requires |
| `status` | Lifecycle state |

The engine adds `created_at`, `updated_at`, `history`, `builder_agent`,
`reviewer_agent`, `verifier_agent`, `verification_passed`, `owner_approval`,
report paths and SHA-256 hashes.

### Create and validate

```powershell
python scripts/agent_handoff.py init
python scripts/agent_handoff.py template --id T-101 > .handoff/specs/T-101.json
# edit the spec
python scripts/agent_handoff.py create --spec .handoff/specs/T-101.json
python scripts/agent_handoff.py validate
```

`create` rejects a task whose `allowed_files` overlap an active task. A deliberate
read-only overlap needs `--allow-overlap`, but parallel code tasks should never need it.

## 2. Handoff report

Every builder, reviewer and verifier report is a Markdown file with exactly these ten
sections, in this order and with non-empty bodies. The validator accepts `## 1. Task ID`
and `## 1 Task ID`; the dotted form is preferred:

```markdown
## 1. Task ID
T-101

## 2. Work completed
...

## 3. Files inspected
...

## 4. Files changed
`path/one` or None

## 5. Decisions made
...

## 6. Tests executed
...

## 7. Actual test results
...

## 8. Limitations
...

## 9. Dependencies
...

## 10. Recommended next action
...
```

Paths in `Files changed` are backticked. The validator checks that each claimed path is
inside `allowed_files` and not inside `restricted_files`. A report that says `None` is
accepted; an unchecked prose path is not treated as a change. This is a **write/claim**
check only: listing a restricted path under `Files inspected` is allowed, and no task is
failed for reading `.env*`-style secrets that a separate instruction already denies (the
agent permission layer enforces those independently).

Report locations:

```text
.handoff/agents/<agent>/<task-id>.md          builder report
.handoff/agents/<reviewer>/<task-id>-review.md  reviewer report
.handoff/agents/<verifier>/<task-id>-verify.md  verifier report
```

The orchestrator copies accepted reviews/verifications into:

```text
.handoff/reviews/
.handoff/verification/
```

Only the orchestrator or the report author writes in these locations; no worker edits
another agent's report.

## 3. Lifecycle

| Command | Allowed transition | Rule |
|---|---|---|
| `assign --id --agent --session` | PLANNED/BLOCKED/FAILED → ASSIGNED | agent must match the contract |
| `start --id` | ASSIGNED → IN_PROGRESS | — |
| `submit-review --id --report` | IN_PROGRESS → REVIEW | report valid; hashes stored |
| `record-review --id --reviewer --report` | REVIEW → VERIFICATION | reviewer ≠ builder |
| `record-review ... --fail` | REVIEW → NEEDS_REVISION | findings preserved |
| `resubmit --id --report --reason --evidence` | NEEDS_REVISION → REVIEW | revision recorded; evidence required |
| `record-verification ...` | VERIFICATION → VERIFICATION | verifier ≠ builder and reviewer; test report required |
| `record-verification ... --fail` | VERIFICATION → NEEDS_REVISION | failed tests are not success |
| `approve --id --approver orchestrator --evidence` | VERIFICATION → APPROVED | verification passed; evidence required |
| `block --id --reason` | active → BLOCKED | explicit missing input/provider |
| `fail --id --error --evidence` | active → FAILED | writes timestamped failure record |
| `retry --id --reason --safe` | FAILED/BLOCKED → PLANNED | refuses unless safe; preserves attempt |
| `cancel --id --reason` | active → CANCELLED | terminal |

`APPROVED` means the **workflow** gate passed. `owner_approval` remains `PENDING`; the
owner makes the product decision. The tool never silently converts a failed verification
into approval.

## 4. Independence rules

- The builder cannot be the reviewer.
- The verifier cannot be the builder or the reviewer.
- The approver cannot be the builder, reviewer or verifier.
- A reviewer is read-only. If a fix is needed, the orchestrator creates a separate fix
  task for the builder and re-runs review.
- A builder never edits its own review report or verification report.

## 5. Parallel execution

Start independent children at the same time, not one after another disguised as parallel.

```text
Task A (ui-ux-designer)  ─┐
Task B (product-architect)├─ started together; distinct allowed files
Task C (security-reviewer)┘
```

Code tasks additionally require:

- a named worktree/branch per task;
- no shared file ownership;
- an integration task owned by the orchestrator after reviews;
- no automatic merge before review.

## 6. Failure records

`fail` writes a record such as:

```text
.handoff/failures/T-104-2026-12-09T122501Z.json
```

It contains the task ID, timestamp, error, evidence path, previous state, attempt number,
preserved deliverables and allowed paths. A subsequent safe retry appends to
`retry_log`; it does not delete the failure. If a provider is unavailable, record that
fact and use a different available specialist or leave the task BLOCKED.

## 7. Freebuff external delegation

Freebuff `0.2.38` is **one external CLI agent**, not a native OpenCode subagent and not a
multi-agent pool. It is driven by:

```text
D:\OPEN\HAXNO_AI_Command_Center\scripts\freebuff_driver.py
```

Rules:

- Use an isolated copy of only the public files needed for the bounded task.
- One task per run; no JSON/print mode exists in Freebuff 0.2.38.
- The driver waits for the interactive prompt, submits one line, and reads Freebuff's own
  `chat-messages.json` plus `run-state.json`. A completion requires a completion time and
  no error state; the screen text is not trusted as evidence.
- Preserve the transcript and final reply. If the provider is signed out, interrupted or
  times out, record the failure and do not mark the task successful.
- Freebuff cannot see OpenCode's registry or tools unless a task explicitly gives it a
  file copy. Do not claim otherwise.

## 8. Evidence retention

`.handoff/` is ignored by this repository's existing `.gitignore`. Curated examples and
test evidence must therefore be copied to tracked `docs/multi-agent-evidence/` before a
commit, while runtime state remains under `.handoff/`. Report hashes in task JSON make a
later changed report detectable.

## 9. Reconciliation

```powershell
python scripts/agent_handoff.py status
python scripts/agent_handoff.py reconcile
python scripts/agent_handoff.py validate
```

`reconcile` reports counts, workflow-approved tasks ready for owner approval, tasks
awaiting orchestrator approval, blocked/failed/revision work, and evidence paths. It does
not infer success from a report's prose.
