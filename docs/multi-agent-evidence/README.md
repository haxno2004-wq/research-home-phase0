# Multi-agent evidence

This directory holds **tracked** copies of the evidence used by
`docs/MULTI_AGENT_TEST_REPORT.md`. Runtime task state remains under the project-level
`.handoff/` directory, which the existing repository `.gitignore` excludes.

## Discovery

- `agent-list.txt` — full `opencode agent list` output from OpenCode 1.19.6.
- `agent-registry.txt` — the nine custom agent IDs and modes extracted from that output.
- `project-skills.txt` — the seven project skill IDs discovered by `opencode debug skill`.

## Freebuff T-104

- `FREEBUFF_T-104.md` — report written by the Freebuff CLI in its isolated working copy.
- `FREEBUFF_T-104-chat-messages.json` — Freebuff's own session record; the authoritative
  evidence of the completed turn (`isComplete: true`, `completionTime: 2m 52s`, 11 tool
  blocks including `write_file`).
- `FREEBUFF_T-104-terminal-error.log` — the 25-line terminal tail captured after the
  successful turn; it ends in a 409 `session_superseded` error and is **not** the
  successful transcript. The driver did not preserve the completed TUI screen.
- `FREEBUFF_T-104-TASK.md` — the one-line task given to Freebuff.
- `FREEBUFF_T-104-run-summary.md` — corrected outcome, evidence explanation and hashes.
- `tasks/T-104.json` — the task contract recorded for the external run.

```text
BCD6F53F3FA7D9F5E24AB772034C1F205E2C2FE826B7EDB39DBDE226F277B762  FREEBUFF_T-104-chat-messages.json
46DAAD095BA4C6287D5AAB44B0F20F067F92339CF1F81183FF085D3E8E65DB67  FREEBUFF_T-104-terminal-error.log
7E1877EADA3A5AB6A37B5B055E8F0796CBD69B37861828E2E42BBE4AEF3832BA  FREEBUFF_T-104.md
DA581EE3EF4DBA8BB362EC8374EF2A8E0867E95926DAC05CBE5790B8AAEB6F4C  FREEBUFF_T-104-TASK.md
```

The successful terminal transcript was not preserved; the chat record is the evidence of
the completed turn. The first version of the run summary incorrectly treated the terminal
log as a success; the independent review caught it and the package was corrected.

## Native task evidence

Builder/reviewer/verifier reports and their task JSON are copied here after the
corresponding lifecycle gate. The originals live under:

```text
.handoff/agents/<agent>/<task-id>.md
.handoff/tasks/<task-id>.json
.handoff/reviews/
.handoff/verification/
```

## Honesty note

The Freebuff task contract was recorded after the isolated CLI run because the run was
first used to establish that the external integration worked. The artifact, transcript
and timestamps are the original ones; the contract is a truthful record of the task, not
a claim that it existed before the run. This is called out in the test report.
