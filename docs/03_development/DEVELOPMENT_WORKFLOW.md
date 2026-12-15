# Development Workflow

**Project:** Research Intelligence & Collaboration Platform  
**Orchestrator:** OpenCode (primary)  
**Version:** 1.0  
**Date:** 2026-12-10

## 1. Workflow Stages

1. **Product requirements** — Defined by owner, captured in task contract.
2. **Architecture review** — product-architect reviews requirements against existing architecture.
3. **Task decomposition** — Orchestrator breaks work into bounded tasks with unique IDs.
4. **Agent assignment** — Tasks assigned to specialist subagents based on skill match.
5. **Implementation** — Agent executes task in isolated worktree/branch, editing only allowed files.
6. **Automated testing** — QA runs unit, integration, and accessibility tests.
7. **Independent code review** — code-reviewer (not the builder) reviews deliverable.
8. **Security review** — security-reviewer (read-only) reviews for auth/authz/privacy risks.
9. **Integration** — Orchestrator integrates only approved changes.
10. **Acceptance testing** — Owner or designated approver verifies against acceptance criteria.
11. **Documentation** — documentation-specialist updates docs/ and AGENTS.md as needed.
12. **Human approval** — Owner gives final approval before release.

## 2. Task Lifecycle States

| State | Meaning |
|-------|---------|
| PLANNED | Task contract created, not yet assigned |
| ASSIGNED | Task assigned to an agent |
| IN_PROGRESS | Agent is actively working |
| REVIEW | Builder report submitted, awaiting independent review |
| VERIFICATION | Independent verifier checking evidence |
| APPROVED | Task accepted by orchestrator (owner approval still needed for release) |
| NEEDS_REVISION | Review found issues; builder must revise |
| BLOCKED | Task cannot proceed due to external dependency |
| FAILED | Task execution failed; recorded with timestamp |
| CANCELLED | Task intentionally cancelled |

## 3. Task Contract Fields

Every task must include:
- Task ID (T-###)
- Objective
- Assigned agent (one agent only)
- Priority (P0-P3)
- Dependencies (task IDs, not prose)
- Required inputs
- Allowed files (paths the agent may edit)
- Restricted files (paths the agent must not edit or claim)
- Expected deliverables
- Acceptance criteria
- Test requirements
- Current status
- Review result

## 4. Handoff Structure

```
.handoff/
  tasks/          Task contract JSON files
  reviews/        Independent review reports
  verification/   Verification evidence and captured command output
  failures/       Failure records with timestamps
  decisions/      Orchestrator rulings and decisions
  agents/         Per-agent report output
  specs/          Task specifications
  evidence/       Captured artifacts (hashes, chat records, etc.)
```

## 5. Parallel Work Rules

- Independent tasks may run in parallel when inputs are stable and allowed output paths do not overlap.
- Never let two agents edit the same file simultaneously.
- Code work always gets an isolated branch or worktree.
- Reviewers must not review their own implementation.
- Security reviewers are read-only.
- QA independently verifies deliverables.

## 6. Failure Handling

1. Record the failure with timestamp.
2. Preserve partial outputs.
3. Identify whether retry is safe.
4. Retry only when appropriate.
5. Use another specialist if possible.
6. Never mark a failed task as complete.
7. Never relabel a failure as success.

## 7. Testing Requirements

- Unit tests for each domain layer.
- Integration tests for API endpoints.
- Accessibility tests (keyboard, focus, contrast).
- Regression tests after each change.
- Dependency and security checks.
- Playwright for end-to-end testing where a browser is available.

## 8. Git and Branch Conventions

- Feature branches named after task ID (e.g., T-101-feature).
- No commits on main without review approval.
- No force-push to shared branches.
- Worktrees used for parallel implementation where practical.

## 9. Documentation Requirements

- Every completed task produces a ten-section handoff report.
- AGENTS.md updated when workflow changes.
- Architecture docs updated when system design changes.
- Changelog updated for every released change.

## 10. Prohibited Shortcuts

- Never claim a task is complete merely because a configuration file exists.
- Never fabricate test results or agent execution records.
- Never skip independent review.
- Never let a builder self-approve.
- Never expose credentials or secrets.
- Never install paid services without approval.
