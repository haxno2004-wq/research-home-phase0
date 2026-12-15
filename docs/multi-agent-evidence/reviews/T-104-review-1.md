# T-104 independent code/document review

## 1. Task ID

T-104 — independent review of the external Freebuff verification report. **Verdict: BLOCKING — do not approve T-104 as independent verification.** The report's two substantive claims are correct on re-check, but the only preserved transcript is a failed Freebuff session (`session_superseded`), not the successful run the report claims. The successful transcript is missing. The report also has several minor factual/evidence errors that should be corrected before re-submission.

## 2. Work completed

- Read the task contract and spec (`.handoff/tasks/T-104.json`, `.handoff/specs/T-104.json`), the builder report (`.handoff/agents/freebuff-external/T-104.md`, 78 lines), the original artifact (`.handoff/evidence/FREEBUFF_T-104-original.md`, 78 lines; textually identical in the inspected content), the task prompt (`.handoff/evidence/FREEBUFF_T-104-TASK.md`, 1 line), the transcript (`.handoff/evidence/FREEBUFF_T-104-session.log`, 25 lines), the decision note (`.handoff/decisions/T-104-contract-timing.md`), the tracked evidence (`docs/multi-agent-evidence/README.md`, `FREEBUFF_T-104.md`, `FREEBUFF_T-104-session.log`, `FREEBUFF_T-104-run-summary.md`), and the T-104 section of `docs/MULTI_AGENT_TEST_REPORT.md`.
- Read `docs/design/research-home/UI_AUDIT.md` (268 lines; §§3, 4.1, 5/P1-12, 10, 13, cross-review record) and `docs/design/research-home/DESIGN_SYSTEM.md` (466 lines; §2.1 light-theme table, §2.2 dark-theme table, §2.3 rail palette, §7 accessibility standard).
- Read `research_hub/static/style.css` (1,851 lines) at the relevant ranges: `:root` blocks 6/24, 838/859, 1247/1296; editorial layer 1031-1109; late component layer 1500-1624; responsive/print tail 1716-1851. Searched all `.feed-item`, `.feed-list`, `.home-grid`, `@media`, `@layer`, `!important`, and the Reading Room hex values.
- Read `scripts/agent_handoff.py` (heading list, heading regex, report file validation, hash computation) and `docs/TASK_HANDOFF_PROTOCOL.md` (evidence/failure rules).
- Independently re-derived both claims rather than trusting the report; recomputed the four WCAG ratios and the report's controls with the WCAG 2.x sRGB relative-luminance formula.
- Checked the ten-section format against `REPORT_HEADINGS` and `REPORT_HEADING_RE`.
- Did not edit any builder-owned file; the only file written is this review report.

## 3. Files inspected

- `.handoff/tasks/T-104.json` (task contract, 91 lines) and `.handoff/specs/T-104.json` (44 lines).
- `.handoff/agents/freebuff-external/T-104.md` (78 lines).
- `.handoff/evidence/FREEBUFF_T-104-original.md` (78 lines), `.handoff/evidence/FREEBUFF_T-104-session.log` (25 lines), `.handoff/evidence/FREEBUFF_T-104-TASK.md` (1 line).
- `.handoff/decisions/T-104-contract-timing.md` (13 lines); `.handoff/failures/` listing (T-102 and T-103 records; no T-104 record).
- `docs/multi-agent-evidence/README.md`, `docs/multi-agent-evidence/FREEBUFF_T-104.md`, `docs/multi-agent-evidence/FREEBUFF_T-104-session.log`, `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md`.
- `docs/MULTI_AGENT_TEST_REPORT.md` (T-104 sections, lines 87-124).
- `docs/design/research-home/UI_AUDIT.md` (268 lines) and `docs/design/research-home/DESIGN_SYSTEM.md` (466 lines).
- `research_hub/static/style.css` (1,851 lines), relevant ranges cited below.
- `scripts/agent_handoff.py` (read-only; headings and validation) and `docs/TASK_HANDOFF_PROTOCOL.md` (read-only; evidence rules).
- Not read: `index.html`, `app.js`, `.env*`, `data/documents/**`, database files, or Freebuff's `chat-messages.json`/`run-state.json`.

## 4. Files changed

None (read-only review; no builder-owned file was edited).

## 5. Decisions made

1. Treated the report as the builder artifact and checked its claims against the actual source files, not against its own prose.
2. Separated substantive correctness (both claims hold) from provenance/evidence (the preserved transcript does not support the claimed successful run).
3. Judged claim 1 by cascade mechanics — specificity and source order — rather than by rendering; there is no `@layer` in `style.css` and no enclosing `@media` around the two rules.
4. Recomputed the ratios with the WCAG 2.x formula; used the report's ±0.02 tolerance; treated the stated hex values as the intended tokens.
5. Did not run shell or the handoff validator; the orchestrator will run `check-report` and the hash check. The one attempted shell listing was permission-denied, so the review used the read-only file tools.
6. Did not inspect `.env*`, `data/documents/**`, or database files.
7. Applied the task's acceptance criteria and the protocol's independence/evidence rules; a passing format validation is not treated as proof of provenance.

## 6. Tests executed

- Static source inspection (read/grep) of the CSS declarations and source order; `grep` for `@layer` (none), `!important` (18 matches), and the five Reading Room hex values (no matches).
- Manual WCAG 2.x recomputation for the four requested pairs and the report's control pairs: sRGB linearisation, relative luminance, `(Lmax+0.05)/(Lmin+0.05)`.
- Format check against `scripts/agent_handoff.py:68-80` (the ten headings and the optional-dot regex).
- No pytest, browser render, `getComputedStyle`, screenshot, or `agent_handoff.py check-report` was run in this review; the orchestrator will run the validator. No shell command completed.

## 7. Actual test results

### Claim 1 — PASS (verified independently)

`style.css:1049-1050` declares `.feed-item{background:transparent;border:0;border-top:1px solid var(--line);border-radius:0;box-shadow:none;padding:20px 0}`. `style.css:1550-1552` later declares `.feed-item,.lit-item{position:relative;padding:18px 19px;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--brand);border-radius:9px;box-shadow:var(--shadow);...}`, and `style.css:1553-1554` adds the hover lift. Both are in the base cascade: the nearest preceding `@media` blocks close at `1235-1240`, and the next `@media` starts at `1716`; there is no `@layer` in the file. Both `.feed-item` selectors have specificity (0,1,0), so the later rule wins for the box properties; the later `border` shorthand also overrides the earlier `border-top`. The print rule `style.css:1850` only restores `box-shadow:none` for print. `UI_AUDIT.md:9`, `:58`, `:67`, `:107` are consistent. The report's claim 1 is correct.

### Claim 2 — PASS (verified independently)

The values in `DESIGN_SYSTEM.md:33` (`--paper #F5EFE3`), `:36` (`--ink #1C2A2E` → 12.91), `:38` (`--muted #566565` → 5.32), `:47` (`--copper-ink #8A4528` → 6.19), and `:57` (`--focus #A65C3B` → 4.35) are arithmetically correct. My recomputation: ink 12.9145, muted 5.3228, copper-ink 6.1919, focus 4.3517; the report's 12.914/5.323/6.190/4.350 agrees within its ±0.02 tolerance. The controls also match within rounding (my values: ink-2 6.712, teal 6.517, ink on sheet 13.951, muted on wash 4.832, rail ink on tide 11.641, focus-on-dark on tide 8.321, copper-ink on copper-soft 5.718, rule-strong 3.491, rule 1.384). `--copper` and `--focus` are both `#A65C3B`; 4.35 is consistent with `DESIGN_SYSTEM.md:62` (copper never small text on paper) and `:394-401` (§7: focus rings and control borders need 3:1; text needs 4.5:1). The report's claim 2 is correct. The scope note at `T-104.md:61` is also correct: none of the five Reading Room hex values occur in `style.css`, so these are proposal tokens, not shipped tokens.

### Report format — PASS

The report has all ten required `##` sections, in order, with non-empty bodies. The no-dot headings (`## 1 Task ID`, etc.) are accepted by `scripts/agent_handoff.py:80`; the titles match `REPORT_HEADINGS` at `scripts/agent_handoff.py:68-79`; the Task ID body contains T-104. `check-report` should pass on format. I did not run it; the orchestrator will.

### Evidence and provenance — BLOCKING (do not approve)

**B-1. The only preserved transcript is a failed Freebuff session, not the claimed successful run.** `docs/multi-agent-evidence/FREEBUFF_T-104-session.log:8` and `:14` record `AI_APICallError: Your session ended before this request started...` with `statusCode: 409`, `responseBody: {"error":"session_superseded",...}`; the log ends at `:25` with the `freebuff --continue 2026-12-09T12-25-25.262Z` hint. It contains no assistant turn, no `grep`/`sed`/python tool calls, and no report. Yet `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md:13` claims `freebuff: completed in 190s; 11 tool call(s); completion 2m 52s`, and `docs/MULTI_AGENT_TEST_REPORT.md:97` repeats that claim. The raw transcript and the success claim contradict each other. The report's own claims of `grep -n`, `sed -n`, and python computations (`T-104.md:11-12`, `:37-40`) are therefore unverified by the only transcript. `docs/TASK_HANDOFF_PROTOCOL.md:186-187` requires a failed/interrupted provider run to be recorded and not marked successful; `.handoff/failures/` contains T-102 and T-103 records but no T-104 record. **Remediation:** preserve the successful session's raw transcript (or the driver's `chat-messages.json`/`run-state.json` with a completion time and the tool-call record), or re-run the Freebuff driver with `--cwd` isolation and a transcript, then update the evidence and hashes. Do not accept the run-summary's prose as a substitute for the raw transcript.

**B-2. The recorded transcript hash is the hash of the failed log; the successful transcript is not preserved, so acceptance criterion 4 is not met.** `docs/multi-agent-evidence/FREEBUFF_T-104-run-summary.md:24` and `docs/multi-agent-evidence/README.md:23` record `46DAAD...` for `FREEBUFF_T-104-session.log`, which is the 25-line failed log above. The task's acceptance criterion 4 (`.handoff/tasks/T-104.json:35`) requires the original artifact and transcript preserved with SHA-256 hashes; the artifact hash `7E18...` is recorded (`docs/multi-agent-evidence/README.md:22`, `.handoff/tasks/T-104.json:90`), but the transcript that was hashed is a failed session. The decision note (`.handoff/decisions/T-104-contract-timing.md:5-12`, `docs/multi-agent-evidence/README.md:39-44`) admits the task contract was recorded after the run; that disclosure is honest but does not cure the missing successful transcript. **Remediation:** attach the successful transcript (or re-run), record its hash, and state which session produced the 7,655-byte report. If the successful transcript cannot be recovered, mark T-104 FAILED/NEEDS_REVISION and do not present the report as independent verification.

**B-3. The report's provenance is not independently established.** The task JSON's `builder_report_sha256` (`7e18...`, `.handoff/tasks/T-104.json:90`) is computed by `scripts/agent_handoff.py:462` from the submitted file; the same hash is pre-recorded in the task's `test_requirements` (`.handoff/tasks/T-104.json:41`), so matching it is circular as evidence that the report came from Freebuff. The report itself contains no session ID, timestamp, CLI banner, or tool log. Combined with B-1, the evidence supports "a correct report exists," not "a real Freebuff run produced it." This is the core acceptance criterion 1 failure (`.handoff/tasks/T-104.json:32`). **Remediation:** the orchestrator must either produce the missing raw transcript or re-run the task; it must not approve T-104 on the current evidence. If the report was written or completed by the orchestrator, label it as an orchestrator analysis and do not call it independent verification.

### Non-blocking defects and corrections

**N-1. The `!important` statement is factually too broad.** `T-104.md:46` says "The only counter-override is `box-shadow:none!important` ..."; `T-104.md:38` says the `sed` window was read "to see the only `!important` override (`style.css:1850`, print only)." `research_hub/static/style.css` contains 18 `!important` declarations, including `:54`, `:788`, `:794`, `:799-800`, `:805`, `:1236-1238`, `:1355`, `:1394`, `:1840-1841`, and `:1845-1850`. If the intended meaning is "the only `!important` rule that affects `.feed-item`'s box-shadow," say that; otherwise the sentence is false. **Remediation:** qualify the claim or list the other `!important` rules.

**N-2. Claim 2 lacks line-number citations for the design-system table.** `T-104.md:48-59` cites `DESIGN_SYSTEM.md §2.1` and the token names, but not the table's line numbers; the task prompt says "Cite line numbers" (`.handoff/evidence/FREEBUFF_T-104-TASK.md:1`). The exact rows are `DESIGN_SYSTEM.md:33` (paper), `:36` (ink), `:38` (muted), `:47` (copper-ink), `:57` (focus). **Remediation:** add those line references. The arithmetic itself is correct; this is a conformance/completeness gap.

**N-3. "the six provided files" overstates what was inspected.** `T-104.md:74` says "Verification used only the six provided files..."; `T-104.md:17-22` lists four (`style.css`, `UI_AUDIT.md`, `DESIGN_SYSTEM.md`, `TASK.md`); `T-104.md:69` says `app.js` was not read; `index.html` is never mentioned, although it is one of the five task inputs (`.handoff/tasks/T-104.json:12`). **Remediation:** say "the available copy contained six files; I read these four; `index.html` and `app.js` were not used because the claims do not require them." This is a minor honesty/completeness correction.

**N-4. The dark-theme limitation wording is imprecise.** `T-104.md:66` says "The dark-theme table was not audited beyond the two control pairs above." The two controls (`rail ink on tide` and `focus-on-dark on tide`) are light-theme/surface pairs from `DESIGN_SYSTEM.md:41` and `:58`, not entries in the dark-theme table (`:67-88`). **Remediation:** say "the dark-theme table (§2.2) was not audited; the two dark-surface control pairs are from the light-theme table."

**N-5. Padding is overridden at mobile width.** `T-104.md:46` says the later rule wins for `padding`; that is true in the base cascade, but `research_hub/static/style.css:1776` sets `.feed-item,.lit-item{padding:15px 14px}` inside `@media(max-width:640px)`. This does not affect the claim (the re-box still wins), but a precise report should say "in the base cascade; the ≤640px rule adjusts padding." **Remediation:** add the caveat or leave the claim as base-cascade only.

### Positive checks

- The report's no-render limitation is honest: `T-104.md:42` ("Nothing was rendered"), `:65` ("No browser render or computed-style inspection"), `:78` ("could not confirm rendering"). It does not claim a visual test. Acceptance criterion 3 is met.
- The report does not cite `.env`, DB, or private documents; the isolation claim is consistent with the task prompt. No secret/private-data exposure found.
- The report's claim 1 and claim 2 are substantively correct; it is useful as a cross-check. The defects are provenance/evidence and minor precision, not a wrong conclusion.

### Acceptance-criteria table

| Criterion | Result |
|---|---|
| 1. Real Freebuff run, not orchestrator-written (`.handoff/tasks/T-104.json:32`) | **NOT DEMONSTRATED / BLOCKING** (B-1, B-3) |
| 2. Verifies both claims with line evidence (`.handoff/tasks/T-104.json:33`) | **Claims verified; claim 2 line refs missing** (N-2) |
| 3. States rendering availability; no false visual claim (`.handoff/tasks/T-104.json:34`) | **PASS** |
| 4. Original artifact + transcript preserved with SHA-256 (`.handoff/tasks/T-104.json:35`) | **Artifact hash recorded; transcript hash is of a failed log** (B-2) |
| 5. All ten sections (`.handoff/tasks/T-104.json:36`) | **PASS** (format) |

## 8. Limitations

- I did not run shell or `agent_handoff.py check-report`; the orchestrator will run the validator and the hash check. One attempted shell file listing was permission-denied, so I used the read-only file tools.
- I could not recompute the SHA-256 values; I relied on the recorded hashes in `docs/multi-agent-evidence/` and the task JSON. The textual comparison of the builder report and the original artifact is not a hash comparison.
- I did not inspect the Freebuff driver's `chat-messages.json`/`run-state.json` or the isolated working copy at `C:\Users\HAXNO\AppData\Local\Temp\opencode\freebuff-phase05`; the successful-session evidence may exist there, but it is not in the preserved transcript. The orchestrator should retrieve it if it exists.
- I did not render the page or use `getComputedStyle`; claim 1 is a static cascade analysis. This matches the report's stated limitation.
- I did not read `index.html`, `app.js`, `.env*`, `data/documents/**`, or database files; the two claims do not require them, but the report's "six files" wording is therefore only partly checked.
- `docs/MULTI_AGENT_TEST_REPORT.md` is the orchestrator's narrative; I treated it as a claim to verify, not as independent evidence.
- The review is bounded by the current working tree; if the report or transcript changes after this review, the conclusions may change.

## 9. Dependencies

- The orchestrator must run `python scripts/agent_handoff.py check-report --task-id T-104 --report .handoff/agents/freebuff-external/T-104.md` and the hash check in `.handoff/tasks/T-104.json:41`.
- The successful Freebuff transcript (or a re-run) is required to close B-1/B-2.
- No network, packages, or private data were used.

## 10. Recommended next action

1. **Do not approve T-104 as independent verification.** Record the evidence failure (B-1/B-2) and mark the task NEEDS_REVISION or FAILED, per the protocol.
2. Recover or re-run the Freebuff session: use the driver with an isolated `--cwd` and a raw transcript, preserve the successful transcript and the `chat-messages.json`/`run-state.json` completion record, and update the hashes in `docs/multi-agent-evidence/` and the task JSON. If the 190s/11-tool-call run left a transcript elsewhere, attach it.
3. Correct the report's minor errors before re-submission: the `!important` wording (N-1), the `DESIGN_SYSTEM.md` line refs (N-2), the "six files" wording (N-3), the dark-theme wording (N-4), and the mobile padding caveat (N-5). The two claims themselves can stand as correct.
4. If Freebuff is unavailable under the free allowance, record the failure and leave T-104 BLOCKED; do not have the orchestrator or a design-doc author write the "independent" report. Use the current report only as an unverified cross-check until the evidence is restored.
