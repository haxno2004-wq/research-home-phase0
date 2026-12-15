# Freebuff Integration

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10

## 1. Current Status

| Item | Value | Status |
|------|-------|--------|
| Freebuff installed | Yes | VERIFIED |
| Version | 0.2.38 | VERIFIED |
| Location | C:\Users\HAXNO\AppData\Roaming\npm\freebuff.ps1 | VERIFIED |
| Standalone CLI | Yes | VERIFIED |
| OpenCode integration | No native integration | DISCOVERED |
| Authentication | Manual (`freebuff login`) | NOT VERIFIED |
| Independent sessions | Supported via CLI | DISCOVERED |
| Multiple agents | Single CLI agent, not a pool | DISCOVERED |
| Persistent artifacts | Yes (chat records, reports) | VERIFIED |
| Bounded engineering tasks | Supported | VERIFIED (T-104) |

## 2. Verified Freebuff Work

Task T-104 ("Freebuff independent verification of two Phase 0 claims") was executed by Freebuff:

- **Duration:** 190 seconds
- **Tool calls:** 11
- **Report:** 7,655 bytes (`.handoff/agents/freebuff-external/T-104.md`)
- **Chat record:** `.handoff/evidence/FREEBUFF_T-104-chat-messages.json` (105,981 bytes)
- **Terminal log:** `.handoff/evidence/FREEBUFF_T-104-terminal-error.log` (25-line 409 `session_superseded` tail)
- **SHA-256 hashes:** Recorded in `.handoff/verification/T-104-command-output.txt`

## 3. Freebuff Driver

`scripts/freebuff_driver.py` exists (17KB) — a stdlib-only Python driver that:
- Starts the interactive Freebuff CLI
- Waits for its input prompt
- Sends the task from a UTF-8 temp file
- Watches for `isComplete: true` with non-null `completionTime`
- Requires `run-state.json` to not be an error
- Does not infer success from screen text
- Passes `--trust-agents` by default

## 4. Limitations

- Freebuff free allowance is limited (observed ~5 free hours/day).
- `freebuff login` is manual; sessions can expire.
- A limit or sign-out is reported as unavailable, not retried blindly.
- Child sessions in OpenCode are denied shell; Freebuff driver runs in the orchestrator session.
- No automatic merge or approval from Freebuff output.

## 5. Additional Evidence

Freebuff also produced three commits on the sibling `HAXNO_AI_Command_Center` repository (`master` branch):
- `b09a74d` — Relay loop pid registration
- `de71857` — Security review of auth/session/request surface
- `82be11c` — Kill timed-out launcher with whole tree

All carry `Generated with Codebuff` / `Co-Authored-By: Codebuff` trailers. These commits are NOT merged into research-home-phase0.

## 6. Integration Status

Freebuff is **genuinely connected and usable** as an external CLI agent. It is not a native OpenCode subagent. Integration is via the `freebuff_driver.py` stdlib script and direct CLI invocation.
