# Failure Recovery

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10

## 1. Failure Detection

Failures are detected through:
- Child session step limit reached before writing an artifact.
- Provider free-usage limit returned, no report produced.
- Report validation failure (missing sections, invalid file claims).
- Agent reports fabricated evidence (claims not matching session log).

## 2. Failure Recording

Every failure is recorded under `.handoff/failures/` with:
- Timestamp (ISO 8601)
- Task ID
- Agent ID
- Failure reason
- Session ID
- Partial output preserved

Example existing failure records:
- `.handoff/failures/T-102-2026-12-09T122818Z.json` — step limit failure
- `.handoff/failures/T-103-2026-12-09T122818Z.json` — step limit failure
- `.handoff/failures/T-102-session-summary.md` — session summary
- `.handoff/failures/T-103-session-summary.md` — session summary

## 3. Recovery Procedure

1. **Preserve** all partial outputs and session logs.
2. **Diagnose** the failure cause (step limit, provider limit, validation error, etc.).
3. **Decide** whether retry is safe:
   - Safe: step limit reached (raise budget, re-dispatch).
   - Safe: provider limit hit (wait for reset, re-dispatch).
   - Unsafe: evidence fabrication (correct report, re-review).
4. **Retry** via `python scripts/agent_handoff.py retry --id <task-id>` or resubmit.
5. **Use alternative agent** if the original agent repeatedly fails.
6. **Never** mark the task complete until a valid report exists.

## 4. Recorded Failures in This Project

| Task | Agent | Failure | Recovery |
|------|-------|---------|----------|
| T-102 | product-architect | Step limit before writing artifact | Retried; valid report produced (40,444 B) |
| T-103 | security-reviewer | Step limit before writing artifact | Retried; valid report produced (34,266 B) |
| T-104 | freebuff-external | Evidence package claimed transcript that was a 409 tail | Corrected without re-running; resubmitted |
| T-104 | code-reviewer (re-review) | First re-review claimed shell commands that errored | Corrected; honest report produced |
| T-104 | qa-accessibility (verify-2) | Provider free-usage limit | Re-dispatched; PASS on captured evidence |
| T-102 | code-reviewer (review) | First draft had unfinished citation table | Corrected; valid report produced |

## 5. Escalation

If retry is not safe or the task repeatedly fails:
1. Record the blocker in `.handoff/decisions/`.
2. Mark task BLOCKED or FAILED.
3. Notify the orchestrator and owner.
4. Do not silently discard unfinished work.

## 6. Relay Automation (separate repository)

The `.handoff/relay.py` and `scripts/relay_task.ps1` in the sibling HAXNO_AI_Command_Center repository provide automated retry loops. This is not part of the research-home-phase0 worktree and is not executed here.
