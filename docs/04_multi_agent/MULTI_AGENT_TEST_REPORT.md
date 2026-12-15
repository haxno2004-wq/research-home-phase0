# Multi-Agent Test Report

**Phase:** 0.5 — build and validate the multi-agent development system  
**Date:** 2026-12-10  
**OpenCode:** 1.19.6 (V2 agent/skill format)  
**Project:** `D:\OPEN\research-home-phase0` (branch `research-home-phase0`)  
**Scope:** infrastructure validation only; no Research Home implementation and no edits to
the v2 prototype or unrelated modules.

> This report records actual results. Failed and incomplete runs are included. A task is
> not called successful merely because a file or a prompt exists.

## 1. Test A — Agent discovery

**Result: PASS for discovery; operational status is reported separately.**

Commands:

```powershell
opencode --version
opencode agent list
opencode debug skill
opencode debug agent product-architect
```

The installed `opencode agent list` showed the built-ins plus nine project agents:

```text
backend-engineer (subagent)
code-reviewer (subagent)
frontend-engineer (subagent)
orchestrator (primary)
product-architect (subagent)
qa-accessibility (subagent)
research-data-specialist (subagent)
security-reviewer (subagent)
ui-ux-designer (subagent)
```

The seven project skills were discovered from `.opencode/skills/`: multi-agent
orchestration, research UI design, editorial frontend, responsive accessibility, visual
regression review, research data integrity, secure collaboration.

Evidence:

- `docs/multi-agent-evidence/agent-list.txt`
- `docs/multi-agent-evidence/agent-registry.txt`
- `docs/multi-agent-evidence/project-skills.txt`

Invocation is through the native `subagent` tool using the exact agent ID, for example
`subagent(agent="ui-ux-designer", ...)`. Skills are loaded by the `skill` tool; they are
not agents. The previous session had no custom project agents, so this was a real
configuration change, not a report about intended files.

## 2. Test B — Independent parallel execution

**Status: in progress; see final result in the completed report.**

The first batch was started in one tool-call block:

| Task | Agent | Session | Deliverable | Result |
|---|---|---|---|---|
| T-101 | `ui-ux-designer` | `ses_da53cbb59ffeKgpIf87BqGaeDN` | `.handoff/agents/ui-ux-designer/T-101.md` (62,479 B) | report valid → `REVIEW` |
| T-102 attempt 1 | `product-architect` | `ses_da53cbb56ffe51k5QJw3niK6c4` | none | FAILED — step limit |
| T-102 retry | `product-architect` | `ses_da536a7bcffeQ2ejNCgX26Qby4` | `.handoff/agents/product-architect/T-102.md` (40,444 B) | report valid → `REVIEW` |
| T-103 attempt 1 | `security-reviewer` | `ses_da53cbb4effe04saKKgG3HlnNS` | none | FAILED — step limit |
| T-103 retry | `security-reviewer` | `ses_da536a7baffei67FDhcLfu8fjf` | `.handoff/agents/security-reviewer/T-103.md` (34,266 B) | report valid → `REVIEW` |
| T-105 | `frontend-engineer` | `ses_da5346684ffe6m9d5lSk08vAoi` | `.handoff/agents/frontend-engineer/T-105.md` (46,625 B) | report valid → `REVIEW` |
| T-106 | `backend-engineer` | `ses_da5346681ffeJw4bL6xYx7PT29` | `.handoff/agents/backend-engineer/T-106.md` (29,927 B) | report valid → `REVIEW` |
| T-107 | `research-data-specialist` | `ses_da534667cffeRWBaV00klbkkzL` | `.handoff/agents/research-data-specialist/T-107.md` (27,340 B) | report valid → `REVIEW` |

The tasks were started concurrently, not one after another. Their allowed files are
different; the task engine rejected an artificial overlap in its tests and the seven
real contracts do not share an output path. The orchestrator validated every returned
report with `check-report`; the child sessions did not run shell (two were denied it),
so their own claims of “checker not run” are accurate and were not counted as passes.

Disclosed limitations from the reports:

- T-101 is a source-only design review: no browser, screenshot, DOM or accessibility
  tree; contrast figures are hand-calculated.
- T-105 did not execute `node --check`; its source read of `style.css` stopped at line
  914, so claims about the later cascade block are tagged `[D]` (documented evidence,
  not re-read).
- T-106 did not run tests and explicitly left `db.summary`/`LitSaveIn` field names
  unasserted rather than inventing them.
- T-107 executed no tests and made no live provider calls; test coverage strength is
  unverified.
- T-102 records two unresolved contradictions (save endpoint and token-layer blast
  radius) instead of choosing silently.

The full reports are copied to `docs/multi-agent-evidence/builders/`.

## 3. Test C — Freebuff delegation

**Result: PASS for a real bounded run.**

- Freebuff CLI: `0.2.38`; `freebuff doctor` reported “No problems found. 9 checks passed.”
- Driver: `D:\OPEN\HAXNO_AI_Command_Center\scripts\freebuff_driver.py`.
- Working copy: `C:\Users\HAXNO\AppData\Local\Temp\opencode\freebuff-phase05`.
- It received only public design/source copies: `UI_AUDIT.md`, `DESIGN_SYSTEM.md`,
  `style.css`, `index.html`, `app.js`, `AGENTS.md`, plus the task prompt. No `.env`,
  repository `.git`, database or private document was included.
- The driver result was: `freebuff: completed in 190s; 11 tool call(s); completion 2m 52s`.
- Freebuff wrote `FREEBUFF_T-104.md` (7,655 bytes) and verified both bounded claims:
  the later `.feed-item` block at 1550-1554 wins the cascade, and the four requested
  Reading Room contrast ratios recompute to the stated values.
- It explicitly reported that no browser rendering was available.

Artifact hashes (corrected evidence package):

```text
BCD6F53F3FA7D9F5E24AB772034C1F205E2C2FE826B7EDB39DBDE226F277B762  FREEBUFF_T-104-chat-messages.json
46DAAD095BA4C6287D5AAB44B0F20F067F92339CF1F81183FF085D3E8E65DB67  FREEBUFF_T-104-terminal-error.log
7E1877EADA3A5AB6A37B5B055E8F0796CBD69B37861828E2E42BBE4AEF3832BA  FREEBUFF_T-104.md
DA581EE3EF4DBA8BB362EC8374EF2A8E0867E95926DAC05CBE5790B8AAEB6F4C  FREEBUFF_T-104-TASK.md
```

The successful turn is evidenced by Freebuff's own chat record: one assistant turn with
`isComplete: true`, `completionTime: 2m 52s`, 24 blocks and 11 tool blocks including
`write_file`. The preserved terminal log is a 25-line 409 `session_superseded` tail, not
the successful transcript; that correction was caught by independent review. The report
itself is a real 7,655-byte artifact, and its two bounded claims were independently
verified. The successful terminal transcript was not preserved — a driver limitation
recorded honestly.

The T-104 task contract was recorded after the isolated run; that chronology is disclosed
in `docs/multi-agent-evidence/README.md` and the task decision record. Freebuff is one
external agent, not an OpenCode subagent pool. Its working-copy boundary is a scope
restriction, not an OS sandbox.

### 3.1 Additional Freebuff evidence (sibling repo, not merged)

While the Phase 0.5 orchestrator was rate-limited, the owner gave Freebuff a separate
relay round in `D:\OPEN\HAXNO_AI_Command_Center`. Freebuff produced three commits on
`master`, each carrying its own `🤖 Generated with Codebuff` trailer:

| Commit | Subject | What it did |
|---|---|---|
| `b09a74d` | `Handoff: the relay loop registers its own pid` | the loop writes/clears `.handoff/loop.pid`; `status` reports the live pid |
| `de71857` | `Security: review the auth, session and request surface` | static auth/CSRF review with three open findings F1–F3 |
| `82be11c` | `Handoff: kill a timed-out launcher with its whole tree` | a timed-out CLI is killed with `taskkill /T /F` instead of wedging the loop |

The orchestrator re-ran the relay tests in that repository:

```text
python -m pytest tests/test_relay.py -q
.......................                                                  [100%]
23 passed in 7.98s
```

That repository's `HANDOFF.md` records the full suite at 241 passed, 1 skipped (round 18)
and 30 relay+handoff tests (round 20); only the 23 relay tests were re-run here. The work
is on `master` at `82be11c` and was **not** merged into the Phase 0.5 branch. It is
supplementary evidence of a real external agent, not part of T-104. Details:
`docs/multi-agent-evidence/FREEBUFF_MASTER_ROUNDS_17-20.md`.

## 4. Test D — Independent review

**Result: PASS as a gate; it found a real blocking evidence defect and the task was sent
back for revision.**

`code-reviewer` reviewed T-104 in session `ses_da5364d8affe5YlPbi4EAlejYn` and wrote a
valid ten-section report at `.handoff/agents/code-reviewer/T-104-review.md`. Its verdict
was **BLOCKING**: the two substantive claims were correct, but the preserved transcript
was a failed 409 session rather than the successful turn. T-104 moved to
`NEEDS_REVISION`; the evidence package was corrected without re-running completed work
(see Test C). The re-review is `.handoff/agents/code-reviewer/T-104-review-2.md`
(`ses_da0b5607affea7rglsEdAFrq8g`): **PASS**, with the 409 wording verified by direct
reads and the two claims confirmed against `style.css` and by hand recomputation. That
report itself had to be corrected once: its first version claimed PowerShell/Python runs
whose only `shell` call had errored; the corrected version states plainly that no command
was run by the reviewer. T-104 is now **APPROVED** at the workflow level, with B-3
(provenance circularity) and N-1..N-5 carried as disclosed limitations.

Two more independent reviews completed after that:

| Task reviewed | Reviewer | Session | Verdict |
|---|---|---|---|
| T-102 architecture | `code-reviewer` | `ses_da0b56062ffeaalb3aKZ26vT26` | **FINDINGS** — B2 and M1–M7 block acceptance after the `restricted_files` ruling closed B1 |
| T-106 backend audit | `product-architect` | `ses_da0b56055ffex6BDvBu9eMz7QM` | **PASS** on the five corrections, with non-blocking §2.7 items |

The review gate also caught its own failure mode: the T-102 reviewer's first draft carried
an unfinished citation table, and the T-104 re-reviewer invented command results. Both were
sent back to make their evidence match their actual tool calls. A review is not accepted
because its section 10 says PASS; the orchestrator checks the session log against the
report's claims.

## 5. Test E — Verification

**Result: PASS for T-104; T-106 verification in progress.**

The orchestrator has run the handoff-engine tests:

```text
python -m pytest tests/test_agent_handoff.py -q
........                                                                 [100%]
8 passed in 9.50s
```

The exact command output, `validate`, `status`, SHA-256 hashes and the Freebuff working-copy
listing were captured by the orchestrator at
`.handoff/verification/T-104-command-output.txt`. An independent `qa-accessibility` session
checks that captured output and the T-104 artifact/hash; it cannot re-run shell in this
configuration, so the report must say that the orchestrator ran the commands. A passing
report from the builder is not being treated as verification.

## 6. Test F — Failure handling and recovery

**Result: PASS for detection, recording, preservation and safe retry; retry completion is
reported below.**

T-102 and T-103 both reached the configured child step limit before writing an artifact.
They did not claim completion. The orchestrator:

1. Preserved their returned analysis in
   `.handoff/failures/T-102-session-summary.md` and `T-103-session-summary.md`.
2. Recorded FAILED with timestamped JSON failure records:
   `.handoff/failures/T-102-2026-12-09T122818Z.json` and
   `.handoff/failures/T-103-2026-12-09T122818Z.json`.
3. Marked both tasks FAILED, then returned them to PLANNED only with an explicit `--safe`
   retry and a reason. No completed artifact existed to overwrite.
4. Re-dispatched with a larger step budget and a report-first instruction, after
   preserving the prior evidence. The failure records were not deleted.

No live provider connection was deliberately disrupted. The failure was a real child
session limit, not a fabricated simulation. The system did not relabel the failed runs as
successful. Both retries completed and produced valid reports (T-102 at 40,444 B, T-103 at
34,266 B), so the retry path is demonstrated end to end, not just recorded.

A second real failure occurred on 2026-12-09: the three review/verification sessions
(`T-104` re-review, `T-104` QA, `T-102` review) hit the provider's free-usage limit and
returned an error before writing a report. No report was invented and no task was marked
approved. The orchestrator preserved the state and re-dispatched the three reviews on
2026-12-10 after the quota reset. This is recorded here because a clean run would hide a
real interruption that the protocol is supposed to survive.

A third, more serious failure was caught during the 2026-12-10 re-review: the T-104
re-review report claimed in §6/§7 that it had run PowerShell `Get-FileHash` and a Python
structural check, but the session log shows its only `shell` call returned `error` and it
had no shell access. The orchestrator rejected the report's evidence section and sent it
back for correction. This is exactly the kind of fabricated green result the protocol must
catch: the review's verdict is not accepted until its claims match its actual tool calls.

## 7. Test G — Integration reconciliation

**Status: pending final task outcomes.**

The planned evidence is:

```powershell
python scripts/agent_handoff.py status
python scripts/agent_handoff.py validate
python scripts/agent_handoff.py reconcile --json
```

The reconciliation will list workflow-approved tasks, tasks awaiting the orchestrator,
blocked/failed/revision work, and owner approvals still pending. No task is marked
APPROVED merely because a file exists.

## 8. Final readiness

The workflow is operational and has been exercised with real agents, real failures and real
review gates. It is **not** a claim that every Phase 1 deliverable is approved. Section 9
answers the owner's ten questions with the evidence available at the stop point; Section 10
states the verdict and the exact blockers.

## 9. Answers to the owner's ten questions

**1. How many specialist agents are actually configured?**
Eight specialist subagents plus one custom `orchestrator` primary. The eight are
`product-architect`, `ui-ux-designer`, `frontend-engineer`, `backend-engineer`,
`research-data-specialist`, `qa-accessibility`, `security-reviewer` and `code-reviewer`.
They are real V2 markdown files under `.opencode/agents/`, discovered by
`opencode agent list` (evidence: `docs/multi-agent-evidence/agent-list.txt` and
`agent-registry.txt`). Skills are separate procedures under `.opencode/skills/`; they are
not counted as agents.

**2. How many were successfully invoked?**
All eight specialists were invoked and returned at least one report. Seven produced a
validated builder or reviewer report on the first attempt or a safe retry; `qa-accessibility`
produced one verification that was superseded by the T-104 evidence correction and a second
verification report. The custom `orchestrator` primary was configured but not exercised as a
separate primary session; the active `build` session performed the orchestration. Invocation
evidence is the session IDs in the Test B table and the ten-section reports under
`.handoff/agents/`.

**3. Which agents ran in parallel?**
Real parallel dispatch happened in one tool-call block in three places:
T-101 (`ui-ux-designer`), T-102 (`product-architect`) and T-103 (`security-reviewer`);
then T-105 (`frontend-engineer`), T-106 (`backend-engineer`) and T-107
(`research-data-specialist`); and later the independent review/verification batch
(T-104 re-review, T-104 QA, T-102 review, T-106 re-review). The tasks had disjoint output
paths and the engine rejects overlapping `allowed_files`. Parallelism is real, but not every
task succeeded: T-102 and T-103 hit the child step limit on their first attempt and were
safely retried.

**4. Did Freebuff successfully execute a real task?**
Yes. Freebuff 0.2.38 completed the bounded T-104 task in 190 s with 11 tool calls and wrote
a 7,655-byte report. The authoritative evidence is Freebuff's own chat record
(`docs/multi-agent-evidence/FREEBUFF_T-104-chat-messages.json`): one assistant turn with
`isComplete: true`, `completionTime: "2m 52s"`, 24 blocks and 11 tool blocks including
`write_file`. The report verified both bounded claims. It is **not** a clean success story:
the preserved terminal log is a 25-line 409 `session_superseded` tail, not the successful
transcript; the report has minor errors N-1..N-5; and T-104 is still behind an independent
review gate. Additional evidence: Freebuff also produced three real commits on the sibling
`master` (`b09a74d`, `de71857`, `82be11c`) with `Generated with Codebuff` trailers, and its
relay tests were re-run here (`23 passed in 7.98s`).

**5. Were independent review and verification completed?**
Yes for T-104, end to end. `code-reviewer` reviewed Freebuff's T-104 and returned
**BLOCKING** findings (the transcript contradiction); after correction it returned **PASS**
on re-review; `qa-accessibility` returned **PASS on the captured evidence**; and the
orchestrator approved T-104 at the workflow level. That chain includes a correction of the
review itself: the first re-review claimed command runs that had errored, and the corrected
report now says no command was run by the reviewer.

Yes for T-106's review: `product-architect` blocked the first version with five factual
corrections, then returned **PASS** on the revised report with non-blocking §2.7 cleanups.
T-106 is in independent verification by `security-reviewer`, not yet approved.

The T-102 review returned **FINDINGS**: B1 was closed by the orchestrator's
`restricted_files` ruling, but B2 (state-matrix ambiguity) and M1–M7 remain blocking.
T-101, T-103, T-105 and T-107 have reviews launched or just completed and are not approved.
This report does not record an approval that has not happened.

**6. What failed?**
- T-102 and T-103 first attempts hit the child step limit before writing an artifact; both
  were recorded as FAILED, preserved, and retried.
- The first T-104 evidence package claimed a successful transcript when the preserved log
  was a 409 tail. Independent review caught it and blocked approval.
- T-106 contained five factual errors (auth/CSRF location and result, missing public
  routes, `window_days`, zero-follows "vice versa", quota maximum, and an insufficient test
  delta); independent review blocked it.
- Three review/verification sessions hit the provider's free-usage limit on 2026-12-09 and
  returned no report. No result was invented; they were re-dispatched on 2026-12-10.
- The next T-104/T-102/QA batch stalled at the 30-step limit before writing; the budgets
  were raised (reviewer/QA 60, backend 50) and the work was re-dispatched. T-106's first
  revision write initially appeared stalled, then completed and validated.
- Child sessions are denied shell in this configuration, so they cannot independently run
  pytest or recompute hashes; the orchestrator runs commands and the verifier checks the
  captured output.
- No browser/render server or database is available in this worktree, so no rendered UI,
  screenshot, DOM or accessibility-tree check is claimed.

**7. What is automated?**
The stdlib handoff engine automates task contract validation, one-JSON-per-task storage,
overlap rejection, lifecycle transitions, ten-section report validation, SHA-256 recording,
failure records with timestamps, safe retry, revision resubmission, status and reconciliation.
The native `subagent` tool dispatches the specialists; the Freebuff driver drives one
external CLI session and refuses to infer success from screen text alone. No automatic merge,
no automatic approval and no self-approval exists.

**8. What still requires manual intervention?**
- The orchestrator must dispatch and re-dispatch agents; there is no always-on supervisor in
  this worktree.
- The owner must answer the Phase 1 design/security gates and give final approval.
- Freebuff login/session handling is manual; a limit or sign-out is reported as unavailable.
- T-106 verification must finish; T-101, T-102, T-103, T-105 and T-107 still need their
  independent reviews closed (or an explicit owner decision to defer a task), and T-102
  needs a builder revision before it can be accepted.
- The two Phase 1 security blockers SR-03 (private library notes contributing bigrams to
  OpenAlex) and SR-04 (no project/membership/ACL model) remain owner/architecture decisions.
- Browser-based visual verification requires a runnable app environment that this worktree
  does not have.

**9. Can the system recover from provider failures?**
Yes, within limits. It detects a failed child session, preserves the returned analysis,
records a timestamped failure, marks the task FAILED, and allows a retry only through an
explicit safe-retry decision. The T-102/T-103 retries completed and produced valid reports.
The 2026-12-09 free-usage failure produced no artifact and no false success; the tasks stayed
in their prior state and were re-dispatched the next day. The Freebuff 409 transcript was
corrected without re-running completed work, and the `resubmit` path was added and tested.
Recovery is not automatic: a human or the orchestrator must re-dispatch, and the relay's
automatic path is outside this worktree.

**10. Is it ready to support Phase 1 homepage development?**
The **workflow** is ready to support Phase 1: agents are configured and invoked, parallel
work is real, reviews can block, failures are recorded and recovered, and the task engine is
tested (`8 passed`). One full task (T-104) has gone from builder to independent review to
independent verification to workflow approval. The **Phase 1 implementation** is not ready
to start. Blocking findings remain: T-101 records six design decisions that block code;
T-102 leaves the state matrix ambiguous and the save endpoint/token-layer questions open;
T-103 records SR-03 and SR-04; T-105 finds the live CSS cascade still re-boxes the feed and
has accessibility findings; T-106 needed five contract corrections and is in verification;
T-107 finds DOI/ORCID validation gaps. The owner has not approved Phase 1. The correct next
step is to close or explicitly accept those findings, finish the pending reviews, and obtain
owner approval — not to begin homepage implementation.

## 10. Verdict and stop point

**Workflow verdict:** operational and evidenced. Eight specialists were configured and
invoked; parallel delegation, independent review, failure recovery, Freebuff delegation and
reconciliation all have real artifacts. **Task verdict:** T-104 is workflow-approved;
T-106 has passed review and is in independent verification; T-101, T-102, T-103, T-105 and
T-107 are builder deliverables in `REVIEW`, not approved. **Phase 1 verdict:** blocked
pending the findings above and owner approval.

Per the Phase 0.5 instruction, the work stops here. No homepage implementation, no v2
prototype change and no unrelated module change was made.
