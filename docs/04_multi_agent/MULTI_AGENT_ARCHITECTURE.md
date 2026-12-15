# Multi-Agent Development Architecture

**Phase:** 0.5 — capability and workflow validation  
**Status:** implementation in progress; see `MULTI_AGENT_TEST_REPORT.md` for evidence  
**Scope:** infrastructure only. No Research Home implementation, no v2 prototype edits,
no unrelated product modules.

## 1. Purpose

This architecture makes delegation real enough to audit. It separates five things that
are often conflated:

| Layer | What it is here | What it is not |
|---|---|---|
| Master orchestrator | The primary OpenCode session / project `orchestrator` agent | A separate server or queue |
| Specialist agents | OpenCode native subagents configured in `.opencode/agents/` | A folder of role descriptions |
| External partner | One Freebuff CLI agent reached through `freebuff_driver.py` | A pool of independent Freebuff agents |
| Reusable procedures | Project skills in `.opencode/skills/` | Agent identities |
| Evidence store | One JSON task per work item plus report files under `.handoff/` | A shared mutable board |

OpenCode V2 discovers project `.opencode/agents/<name>.md` files and launches named
subagents in fresh child sessions through the `subagent` tool. The installed CLI is
OpenCode `1.19.6`; the V2 agent and skill documentation was checked before these files
were written. The old repository `HANDOFF.md` / `scripts/handoff.py` workflow remains in
place for the existing product process but is **not** the Phase 0.5 task store. The new
store is project-local `.handoff/` as requested, with one file per task.

## 2. Authority and responsibility

```text
Owner (final approval)
   |
Master orchestrator (decompose, assign, integrate, evidence check)
   |-- native specialist subagent(s)  (fresh child session, own permissions)
   |-- native reviewer / verifier      (independent, read-only unless a fix task exists)
   |-- Freebuff CLI (one external agent, isolated copy, bounded assignment)
   |
.handoff/ (task JSON, reports, reviews, verification, failures, decisions)
```

The master orchestrator is the only actor that changes task state. Workers return
reports; they do not edit a shared task board. A reviewer never reviews its own build.
A verifier is independent of both the builder and reviewer. The owner is the final
authority for product changes; Phase 0.5 test tasks can be workflow-approved by the
orchestrator but remain marked `owner_approval: PENDING`.

## 3. Configured specialist registry

| ID | Mode | Primary responsibility | Default write scope |
|---|---|---|---|
| `product-architect` | subagent | Requirements, architecture, component/API contracts, dependencies | `.handoff/agents/product-architect/**` |
| `ui-ux-designer` | subagent | Editorial research UI, type, colour, layout, responsive/design review | `.handoff/agents/ui-ux-designer/**` |
| `frontend-engineer` | subagent | Approved React/TypeScript or existing-stack UI implementation | `frontend/**`, `web/**`, own reports |
| `backend-engineer` | subagent | FastAPI contracts, business logic, data integration, backend tests | `backend/**`, `api/**`, own reports |
| `research-data-specialist` | subagent | Academic metadata, DOI/ORCID validation, provenance, source quality | `.handoff/agents/research-data-specialist/**` |
| `qa-accessibility` | subagent | Tests, keyboard/accessibility, responsive and visual verification | `.handoff/agents/qa-accessibility/**` |
| `security-reviewer` | subagent | Authn/authz, private manuscripts, collaboration permissions, secrets | `.handoff/agents/security-reviewer/**` |
| `code-reviewer` | subagent | Independent correctness/architecture/maintainability review | `.handoff/agents/code-reviewer/**` |
| `orchestrator` | primary | Task contracts, parallel delegation, gate checks, reconciliation | whole repo, with secret denies |

All specialists are denied edits by default, then allowed only their report directory
and (for the two engineers) their named implementation area. `.env*`, `data/documents/**`
and `data/*.db` are denied. The code reviewer and security reviewer are read-only.
Frontend and backend cannot edit `research_hub/**` in Phase 0.5. The orchestrator has
broad access but still denies the secret/private-data paths.

Stable defaults are intentionally **not** set in the repository config; the current
build session remains the master. `orchestrator` is available for a future primary
session but is not evidence that it has been exercised until the test report says so.

## 4. Reusable skills

Seven project skills install procedures rather than duplicate role descriptions:

- `multi-agent-orchestration` — contracts, parallel/sequential choice, gates, failure.
- `research-ui-design` — editorial research-product design and critique procedure.
- `editorial-frontend` — semantic implementation, CSS layering, states, verification.
- `responsive-accessibility` — viewport/keyboard/contrast matrix and evidence rules.
- `visual-regression-review` — screenshot baseline and comparison procedure (only when
  a browser capability is actually available).
- `research-data-integrity` — identifiers, provider provenance, dedupe, privacy.
- `secure-collaboration` — authn/authz, private manuscripts, CSRF, uploads, secrets.

Skills are loaded through OpenCode's native `skill` tool. They are not called "agents."

## 5. Task isolation

### One task, one file

`.handoff/tasks/T-###.json` holds the contract and lifecycle. `scripts/agent_handoff.py`
is the only writer. This avoids the lost-update problem of a shared task file.

### One agent, one output directory

A worker writes its handoff to `.handoff/agents/<agent>/<task-id>.md`. The permission
rule for that agent allows only its own directory (plus an approved implementation area
for engineers). Two parallel workers therefore cannot overwrite each other's reports.

### One code task, one worktree

Any task that edits shared code must name an isolated worktree/branch in the contract.
Read-only analysis may run concurrently in the main worktree only when it cannot write
outside `.handoff/agents/<agent>/`. The task engine rejects overlapping `allowed_files`
for active tasks. The orchestrator merges only after review and verification.

The existing repository already has separate worktrees; Phase 0.5 does not need a new
orchestration server, queue, Redis, Kafka, or paid service.

## 6. Lifecycle and gates

```text
PLANNED ──assign──> ASSIGNED ──start──> IN_PROGRESS ──submit-review──> REVIEW
                                            │                           │
                                            ├──block/fail              ├──findings──> NEEDS_REVISION
                                            │                           │
                                            └───────────────────────────┴──pass──> VERIFICATION
                                                                                     │
                                                                       verification ──┤
                                                                          pass         ├──> APPROVED
                                                                          fail ────────┘
                                                                                       NEEDS_REVISION

Terminal/exceptional: FAILED, CANCELLED, BLOCKED
```

Required gates:

1. **Builder handoff** — all ten report fields, actual commands and limitations.
2. **Independent review** — reviewer differs from builder; read-only; findings cite files.
3. **Revision** — builder addresses valid findings in a new round; no self-approval.
4. **Verification** — verifier differs from builder and reviewer; tests are re-run.
5. **Orchestrator evidence check** — task state, report hashes, test output and changed
   paths are checked before `approve`. Product release still waits for owner approval.

## 7. Parallelism policy

Parallel is allowed when:

- tasks have no unresolved dependency;
- `allowed_files` do not overlap;
- inputs are stable and read-only;
- no one is editing the same implementation file or running a conflicting live service.

Parallel code tasks require separate worktrees/branches and an explicit integration task.
Database/API changes require an agreed contract first. Shared files have one owner per
round. The orchestrator starts independent children together, records their session IDs,
and then reconciles; it does not claim parallel execution for tasks started one at a time.

## 8. Failure model

- A failed child returns a non-success result or no valid report. The orchestrator records
  the task as `FAILED` with an error, timestamp and evidence path.
- Completed artifacts are preserved. A retry is only allowed with `--safe` and a reason;
  attempts and the previous failure record remain in the task.
- External provider failure (Freebuff login/connection/timeout) is reported as
  unavailable, not converted into a fabricated success. The orchestrator may use an
  available native specialist or leave the task BLOCKED.
- Partial work stays in its isolated copy. It is not merged on the strength of a failed
  run.
- A failure is never relabeled `APPROVED`.

## 9. Security boundaries

- Agents do not receive `.env` values, credentials, private manuscripts or personal data.
- External research checks send only public identifiers (DOI/ISSN/ORCID), never document
  text or private notes.
- Subagents have no external-directory access by default. Freebuff gets a copy of selected
  public design files in a temporary directory, not the repository or data directory.
- Reviewer fixes are separate tasks; reviewers do not silently edit builder files.
- The task engine refuses reports that claim restricted or non-allowed paths.

These are workflow constraints, not a claim that the current application has perfect
security. Application authorization still needs code-level review and negative tests.

## 10. Automation boundary

**Automated:** agent discovery, task creation/validation, state transitions, report
structure/path checks, failure records, report hashes, reconciliation, overlap rejection.

**Manual/orchestrator-controlled:** deciding when tasks are truly independent, assigning a
worktree, deciding whether a retry is safe, judging design quality, approving product
changes, and the owner's final approval.

**Unverified in this phase:** rendered-browser visual regression as a routine workflow,
automatic merge, and any claim that Freebuff can see OpenCode's tools or registry. See the
test report for the exact status.
