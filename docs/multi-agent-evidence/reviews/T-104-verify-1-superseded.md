# T-104 verification — external Freebuff evidence and Phase 0.5 handoff engine

Verifier: `qa-accessibility` (independent of the builder and of the code review).
Date of verification: 2026-12-09. Repository: `D:\OPEN\research-home-phase0`.
This report verifies evidence. It does not approve the task; the orchestrator decides.

## 1. Task ID

T-104 (Freebuff independent verification of two Phase 0 claims) together with the
Phase 0.5 handoff engine: `scripts/agent_handoff.py` and `tests/test_agent_handoff.py`.
The verification questions were: does the preserved evidence show a real external Freebuff
run, are the recorded hashes consistent, and does the handoff engine's own tooling pass.

## 2. Work completed

- Attempted each of the four commands named in the verification request. The shell tool
  refused every invocation with `permission.rejected` ("Permission denied: shell"),
  including a one-word `echo probe`, so no pytest run, CLI run or hash recomputation was
  possible in this session. This is recorded as NOT RUN, not as a pass.
- Read the Freebuff report, the task prompt, the run summary, the transcript (both the
  tracked copy and `.handoff/evidence/` original), the T-104 contract, the contract-timing
  decision note, the T-102/T-103 failure records, and the orchestrator narrative.
- Read `scripts/agent_handoff.py` to determine what `validate` and `status` actually do
  (`cmd_validate` at line 746, `cmd_status` at line 673, `validate_task` at line 140,
  `validate_report` at line 313, `parse_report` at line 238).
- Read `tests/test_agent_handoff.py` (seven test functions) to record what the suite
  covers, without running it.
- Cross-checked `agent-registry.txt`, `project-skills.txt` and `agent-list.txt` against the
  actual `.opencode/agents/*.md` and `.opencode/skills/*/SKILL.md` files (nine agents,
  seven skills; names and modes compared).
- Searched the transcript and the whole repository for the claimed driver completion line.
- Did not open `.env*`, `data/documents/**`, any database file, or any private document.
- Did not claim a browser, screenshot or rendered-UI check: this artefact is a document
  and a CSS cascade claim, and no render tool was available or used.

## 3. Files inspected

- `.handoff/agents/freebuff-external/T-104.md` (78 lines; the submitted report).
- `.handoff/evidence/FREEBUFF_T-104-original.md` (78 lines; head and §1 match the report).
- `.handoff/evidence/FREEBUFF_T-104-session.log` (25 lines; original transcript).
- `docs/multi-agent-evidence/FREEBUFF_T-104.md` (78 lines; tracked report copy).
- `docs/multi-agent-evidence/FREEBUFF_T-104-session.log` (25 lines; tracked transcript).
- `docs/multi-agent-evidence/FREEBUFF_T-104-TASK.md` (1 line; the prompt).
- `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md` (38 lines).
- `docs/multi-agent-evidence/README.md` (44 lines).
- `docs/multi-agent-evidence/agent-registry.txt` (9 lines), `agent-list.txt` (full
  `opencode agent list` output; the nine agents appear at lines 1477-2901),
  `project-skills.txt` (7 lines).
- `docs/MULTI_AGENT_TEST_REPORT.md` lines 80-134 (the T-104 narrative).
- `.handoff/tasks/T-104.json` (91 lines) and `.handoff/specs/`, `.handoff/tasks/*.json`
  (all seven task files, for the `validate` surrogate).
- `.handoff/agents/code-reviewer/T-104-review.md` (122 lines; read to know what was already
  claimed, not adopted as evidence).
- `.handoff/decisions/T-104-contract-timing.md` (13 lines).
- `.handoff/failures/T-103-session-summary.md` (38 lines) and the T-102/T-103 failure JSON
  names; no T-104 failure record exists.
- `scripts/agent_handoff.py` (lines 1-240, 240-399, 600-809) and
  `tests/test_agent_handoff.py` (lines 1-207).
- `.opencode/agents/*.md` (9 files, `mode:` lines) and `.opencode/skills/*/SKILL.md`
  (7 files, `name:` lines).

## 4. Files changed

- `.handoff/agents/qa-accessibility/T-104-verify.md` (created, this report). No other file
  was written; no application, test, evidence or builder-owned file was edited.

## 5. Decisions made

1. Treated the shell denial as a hard limitation. A command I could not execute is
   reported as NOT RUN, never inferred from source code or from another agent's report.
2. Treated `docs/MULTI_AGENT_TEST_REPORT.md` and the run summary as claims to test, not as
   evidence.
3. Re-derived the transcript facts myself by reading both transcript copies and by
   grepping the raw bytes for the claimed completion strings; I did not adopt the existing
   code review's conclusion without reproducing the underlying observation.
4. Distinguished three different questions that are easy to conflate: (a) are the recorded
   hash values mutually consistent, (b) do the files hash to those values, and (c) does a
   matching hash prove external authorship. Only (a) was checkable without a shell; (c) is
   false on its own because the expected hash is pre-recorded in the task's own
   `test_requirements`.
5. Treated textual identity between the report copies as weaker than hash identity, and
   said so explicitly.
6. Judged "the report was written by the external run" by evidence of the run, not by the
   report's prose quality. A correct report can still have unproven provenance.
7. Did not open the Freebuff working copy because the external-directory read was denied;
   I did not attempt to bypass the restriction and did not open any private file.
8. Did not treat the handoff engine's format validator as proof of provenance. A passing
   `check-report` proves headings and path discipline only.

## 6. Tests executed

All commands below were attempted in this session. None executed.

| # | Command (exactly as requested) | Status | Actual output |
|---|---|---|---|
| 1 | `python -m pytest tests/test_agent_handoff.py -q` | NOT RUN | `shell` tool: `{"error":{"type":"permission.rejected","message":"Permission denied: shell"}}` |
| 2 | `python scripts/agent_handoff.py validate` | NOT RUN | same `permission.rejected` |
| 3 | `python scripts/agent_handoff.py status` | NOT RUN | same `permission.rejected` |
| 4 | Recompute SHA-256 of the three evidence files | NOT RUN | same `permission.rejected`; no hashing tool is available to this agent |
| 6 | List `C:\Users\HAXNO\AppData\Local\Temp\opencode\freebuff-phase05` | NOT RUN | `{"error":{"type":"permission.rejected","message":"Permission denied: external_directory"}}` |

A control probe, `echo probe`, returned the same `permission.rejected` error, which
establishes the block is environmental and not command-specific.

Read-only checks that did execute (file tools, no shell):

- `grep` for `completed in` and `tool call` across `docs/multi-agent-evidence/`.
- Repo-wide `grep` for `completed in 190s|190s; 11 tool`.
- `grep` of both transcript copies for `FREEBUFF|feed-item|12.91|contrast|style.css|TASK.md`.
- `grep` for the nine agent IDs in `agent-list.txt`.
- `grep` for `^mode:|^name:` in `.opencode/**/*.md`.
- Static read of `validate_task`/`cmd_validate`/`cmd_status` plus all seven
  `.handoff/tasks/*.json` as a surrogate for `validate` (clearly labelled as such, not as a
  substitute result).

## 7. Actual test results

### 7.1 Command results

Not run. See the table in §6. I cannot state that the suite is green or that `validate`
and `status` pass. Any statement to that effect would be second-hand.

### 7.2 Static surrogate for `validate` (NOT a run)

`validate_task` requires the thirteen `TASK_FIELDS` (lines 53-67), a `T-...` id, a
priority in `{P0..P3}`, a status in `STATUSES`, non-empty string lists, and `created_at`
for any non-`PLANNED` task. All seven task files carry all eleven list/string fields, a
valid-looking status (`REVIEW`) and a `created_at`. This is consistent with `validate`
exiting 0, but it is not a run and I do not report it as one.

`cmd_status` only prints `task_id`, `status`, `agent`, `priority`, `title` per task from
`.handoff/tasks/T-*.json` and returns 0. There is no current-state failure mode visible in
the code path for well-formed files.

### 7.3 Hashes (item 4) — recorded values are mutually consistent, recomputation NOT RUN

Recorded in three places:

```text
7E1877EADA3A5AB6A37B5B055E8F0796CBD69B37861828E2E42BBE4AEF3832BA  FREEBUFF_T-104.md
46DAAD095BA4C6287D5AAB44B0F20F067F92339CF1F81183FF085D3E8E65DB67  FREEBUFF_T-104-session.log
DA581EE3EF4DBA8BB362EC8374EF2A8E0867E95926DAC05CBE5790B8AAEB6F4C  FREEBUFF_T-104-TASK.md
```

- `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md:23-25` — these three values.
- `docs/multi-agent-evidence/README.md:22-24` — the same three values.
- `.handoff/tasks/T-104.json:90` — `builder_report_sha256` = `7e18...` (lower-case form of
  the first value).

The three documents agree with each other. **I did not recompute any digest**, so I can
neither confirm nor refute that the files hash to these values. One provenance weakness is
visible without a shell: `.handoff/tasks/T-104.json:41` already contains the expected
artifact hash inside `test_requirements`, so a later match between task JSON and artifact is
circular as proof that Freebuff produced the file.

Textual comparison only: the tracked report, the submitted report and the original artifact
all begin `# FREEBUFF_T-104 — Independent verification report` / `## 1 Task ID`, all three
were reported as 78 lines by the reader, and the tracked and submitted copies show the same
§10 text. Textual identity is consistent with a copy; it is not a hash check.

### 7.4 Transcript inspection (item 5) — FAIL: the claimed completion line is not in the transcript

The exact line quoted by the run summary and by the narrative is:

```text
freebuff: completed in 190s; 11 tool call(s); completion 2m 52s
```

That line appears **only** in `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md:13`
and `docs/MULTI_AGENT_TEST_REPORT.md:104`. A repo-wide literal search for
`completed in 190s|190s; 11 tool` returned exactly those two documentation matches and
nothing else — not in the tracked transcript, not in `.handoff/evidence/`, nowhere.

The transcript instead ends with a fatal provider error. Exact quoted lines from
`docs/multi-agent-evidence/FREEBUFF_T-104-session.log` (identical tail in
`.handoff/evidence/FREEBUFF_T-104-session.log`):

```text
8: AI_APICallError: Your session ended before this request started. Send your message again to start a new one.
12:  statusCode: 409,
14:  responseBody: "{\"error\":\"session_superseded\",\"message\":\"Your session ended before this request started. Send your message again to start a new one.\"}",
24: To continue this session later, run:
25: freebuff --continue 2026-12-09T12-25-25.262Z
```

The transcript is 25 lines: one long ANSI/TUI bootstrap line plus that Node/SDK stack trace.
A search of the transcript for `FREEBUFF|feed-item|12.91|contrast|style.css|TASK.md` matched
only the ANSI bootstrap line; the readable body (lines 2-25) contains no tool call, no file
read, no ratio, no report text and no assistant turn.

Consequences:

- **The requested "driver's completion line" does not exist in the session log.** The run
  summary asserts it; the preserved raw evidence does not contain it. The summary's claim is
  therefore unverified by its own transcript, and contradicted by the transcript's fatal
  `session_superseded` ending.
- The driver's stdout line would normally live in a driver log rather than the TUI
  transcript, which is a fair objection — but no such driver log exists anywhere in the
  repository (`grep` found none), and the task named the session log as the place to look.
  The absence is reported as an evidence gap, not as proof of fabrication.
- **The premise that the report was written by the external run is NOT CONFIRMED.** I cannot
  show it was orchestrator-written either. What I can state exactly: the only preserved
  transcript records a failed session and contains none of the work the report describes;
  `.handoff/failures/` contains T-102 and T-103 records but no T-104 record; and the report
  contains no session id, timestamp or CLI banner that would tie it to a run.
- The run summary's own sentence "The driver required a recorded completion time and a
  non-error run state" is directly contradicted by the preserved transcript, which records a
  409 `session_superseded`.

### 7.5 Working copy (item 6) — NOT RUN, permission denied

`read` on `C:\Users\HAXNO\AppData\Local\Temp\opencode\freebuff-phase05` returned
`Permission denied: external_directory`. I did not open any file inside it. Therefore I
cannot confirm or refute the isolation claim ("no `.env`, `.git`, database or private
document"). The only support for it is the prompt text ("an isolated copy of six files") and
the run summary; both are claims, not observations. If the driver's `chat-messages.json` /
`run-state.json` exist there, they are exactly the evidence that could close §7.4, and they
were not reachable.

### 7.6 Discovery files (item 7) — PASS (static comparison)

- `docs/multi-agent-evidence/agent-registry.txt` lists nine agents with modes:
  backend-engineer (subagent), code-reviewer (subagent), frontend-engineer (subagent),
  orchestrator (primary), product-architect (subagent), qa-accessibility (subagent),
  research-data-specialist (subagent), security-reviewer (subagent), ui-ux-designer
  (subagent).
- The filesystem agrees: `.opencode/agents/` contains exactly those nine files, and each
  `mode:` line matches the registry (`orchestrator` = primary; the other eight = subagent).
- `docs/multi-agent-evidence/project-skills.txt` lists seven skills with paths. The
  filesystem agrees: seven `SKILL.md` files exist, and each `name:` line matches the listed
  display name (Visual regression review, Research UI design, Research data integrity,
  Secure collaboration, Multi-agent orchestration, Responsive accessibility, Editorial
  frontend).
- The full `agent-list.txt` exists (2,900+ lines of `opencode agent list` JSON/config) and
  contains all nine agents; the registry is a faithful extraction, not an invention.
  `qa-accessibility` — the author of this report — is among them.

Caveat: I verified names and modes by reading files. I did not run `opencode agent list` or
`opencode debug skill`, so I verified that the recorded lists match the checked-in
definitions, not that the CLI emits them identically today.

### 7.7 Report format (static)

The report has the ten required `## N Title` sections in order and the Task ID body contains
`T-104`. Under `parse_report` (line 238) and `validate_report` (line 313) it looks
acceptable, and §4's only backticked path (`FREEBUFF_T-104.md`) is inside the task's
`allowed_files`. This is a source-level reading; `check-report` was NOT RUN.

### 7.8 Accessibility / UI claims

Not applicable and not claimed. The artefact is documentation plus a static CSS-cascade
argument. No browser, screenshot, accessibility tree, contrast measurement of rendered
pixels, keyboard walk or viewport check was performed, and none is reported here. The
Freebuff report itself correctly states that nothing was rendered (`T-104.md:42`, `:65`).

## 8. Limitations

- The `shell` tool was denied for every command, so all three required commands and the
  SHA-256 recomputation are NOT RUN. This is the largest limitation of this verification.
- The external directory containing the Freebuff working copy was denied, so isolation and
  the driver's own completion record could not be inspected.
- No hashing capability was available outside the shell; there is no in-process digest tool.
- The transcript is dominated by ANSI escape sequences and one very long line; literal
  `grep` on the raw bytes is reliable for the strings searched, but I cannot reconstruct the
  on-screen conversation from it.
- I could not confirm byte-for-byte equality of the three report copies or the two transcript
  copies, only identical readable content and line counts (78 and 25 respectively).
- The claimed 7,655-byte size of the report was not verified.
- I did not inspect Freebuff's `chat-messages.json` or `run-state.json`; they are outside the
  readable boundary and are the most likely place a successful-run record would live.
- No browser or render tool was used or available; no visual claim is made in either
  direction.
- This report covers the state of the tree as read today. If evidence files change
  afterwards, these conclusions may not hold.

## 9. Dependencies

- The orchestrator must run, and record the real output of:
  `python -m pytest tests/test_agent_handoff.py -q`,
  `python scripts/agent_handoff.py validate`,
  `python scripts/agent_handoff.py status`.
- The orchestrator (or a session with shell and external-directory access) must recompute
  the three SHA-256 digests and compare them to the recorded values.
- Closing the provenance gap requires the successful Freebuff transcript or the driver's
  completion record (`chat-messages.json` / `run-state.json` with `completionTime` and the
  tool-call list), or a fresh isolated re-run.
- No network, package or private data was used by this verification.

## 10. Recommended next action

FAIL — the T-104 provenance claim does not survive its own evidence, and the three named
commands were not runnable in this session.

Exact evidence for the FAIL: a repo-wide literal search for
`freebuff: completed in 190s; 11 tool call(s); completion 2m 52s` returns only
`docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md:13` and
`docs/MULTI_AGENT_TEST_REPORT.md:104`; the preserved transcript
`docs/multi-agent-evidence/FREEBUFF_T-104-session.log` (25 lines, identical tail to
`.handoff/evidence/FREEBUFF_T-104-session.log`) instead ends at line 8 with
`AI_APICallError: Your session ended before this request started...`, line 12
`statusCode: 409`, line 14 `"error":"session_superseded"`, and line 25
`freebuff --continue 2026-12-09T12-25-25.262Z`. The transcript body contains no tool call,
no `style.css` read, no contrast value and no report text. Per-check status:

| Requested check | Result | Basis |
|---|---|---|
| 1. pytest `tests/test_agent_handoff.py` | NOT RUN | shell denied |
| 2. `agent_handoff.py validate` | NOT RUN | shell denied; static surrogate only |
| 3. `agent_handoff.py status` | NOT RUN | shell denied; code path read |
| 4. SHA-256 recomputation | NOT RUN | no hashing tool; recorded values agree across three documents |
| 5. Driver completion line in transcript | FAIL | line absent from transcript; transcript is a failed session |
| 5b. Report written by the external run | NOT CONFIRMED | no transcript, session id or tool log ties the report to a run |
| 6. Working-copy isolation listing | NOT RUN | external directory denied |
| 7. Registry / skills discovery | PASS | nine agents and seven skills match the filesystem exactly |

Do not approve T-104 as independent verification on the current evidence. The concrete next
steps are: (a) run the three commands with shell access and paste the real output, including
the exit code; (b) recover the successful session record or re-run the Freebuff driver in an
isolated `--cwd` and preserve the raw transcript plus the driver completion record, then
update the hashes; (c) if no successful transcript exists, record T-104 as FAILED with a
failure record and re-run rather than presenting the current report as an external run. The
report's two substantive CSS/contrast claims can stand as a useful cross-check, but they are
not, on this evidence, an independently verified external result.
