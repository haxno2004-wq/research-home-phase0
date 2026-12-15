---
name: Multi-agent orchestration
description: Decompose work into isolated task contracts, delegate in parallel, enforce review/verification and reconcile evidence without shared mutable task files.
---

# Multi-agent orchestration

Use this when more than one agent or worktree is involved, or when a task needs an
independent review/verification gate.

## 1. Decide the shape

- **Single task** if one owner can finish with one review. Still create the task file.
- **Parallel tasks** only when inputs are stable and allowed output paths do not overlap.
- **Sequential tasks** when task B depends on A's contract, schema, or approved artefact.
- Code work always gets an isolated branch/worktree; this repo's `.handoff/` is
  gitignored runtime state, not a coordination database.

## 2. Write the contract before delegating

Create one JSON file per task, then validate it:

```powershell
python scripts/agent_handoff.py template > .handoff/tasks/T-001.json
# edit the JSON: objective, agent, priority, dependencies, inputs,
# allowed_files, restricted_files, deliverables, acceptance_criteria, test_requirements
python scripts/agent_handoff.py create --spec .handoff/tasks/T-001.json
```

Rules:
- Every task has a unique ID and exactly one assigned agent.
- `allowed_files` names only files/directories the agent may edit; handoff reports go
  under `.handoff/agents/<agent>/<task-id>.md`.
- `restricted_files` always includes `.env*`, `data/documents/**`, `data/*.db` and any
  module owned by another task.
- `dependencies` lists task IDs, not prose. Unresolved dependencies mean PLANNED.
- No shared mutable task board is written by workers. The orchestrator owns state changes
  through `scripts/agent_handoff.py`.

## 3. Delegate

- Use the project `subagent` tool or the `orchestrator` primary agent. Give the child the
  task ID and the contract path; do not paste secrets or private manuscript text.
- Independent read-only tasks may run concurrently. Start them together and record the
  returned session IDs.
- Before a code task starts, run `git status`; confirm the worktree and branch.
- A worker may only edit its own task output path and its allowed implementation paths.
- If a task is blocked, it returns BLOCKED with the missing input; do not guess.

## 4. Enforce the lifecycle

```text
PLANNED -> ASSIGNED -> IN_PROGRESS -> REVIEW -> VERIFICATION -> APPROVED
                         |              |            |
                         +-> BLOCKED    +-> NEEDS_REVISION
                         +-> FAILED     +-> FAILED
```

Commands:

```powershell
python scripts/agent_handoff.py assign --id T-001 --agent ui-ux-designer --session ses_...
python scripts/agent_handoff.py start --id T-001
python scripts/agent_handoff.py submit-review --id T-001 --report .handoff/agents/ui-ux-designer/T-001.md
python scripts/agent_handoff.py record-review --id T-001 --reviewer code-reviewer --report .handoff/reviews/T-001-code-reviewer.md
python scripts/agent_handoff.py record-verification --id T-001 --verifier qa-accessibility --report .handoff/verification/T-001-qa.md
python scripts/agent_handoff.py reconcile
```

The reviewer and verifier must differ from the builder. The orchestrator checks the
actual evidence before approval; owner approval is still required for product changes.

## 5. Failure handling

- Preserve completed files. Never delete partial work to make a retry look clean.
- `fail --id ... --error "..." --evidence path` writes a timestamped failure record.
- Retry only if the work is safe to repeat and no completed output would be overwritten.
- If an external provider is unavailable, record it and use an available specialist or
  leave the task BLOCKED. Do not invent an alternate result.
- Reconciliation reports what is ready for owner approval, not what you hope is ready.
