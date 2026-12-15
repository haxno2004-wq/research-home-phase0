# Agent Registry

**OpenCode:** 1.19.6 (V2 agent format)  
**Project root:** `D:\OPEN\research-home-phase0`  
**Discovery command:** `opencode agent list` (run from the project root)  
**Invocation:** the master uses the native `subagent` tool with the exact agent ID.
Specialists are `mode: subagent`; they run in fresh child sessions. The `orchestrator`
is `mode: primary`.

All agents inherit the session model unless a model is set. The registry intentionally
does not pin a provider model: the parent session's model applies.

## 1. Specialist agents

| Agent ID | Mode | Steps | Editable scope | Invocation evidence |
|---|---|---:|---|---|
| `research-orchestrator` | primary | 60 | `.handoff/agents/research-orchestrator/**` | Configured; discovered by OpenCode; not yet invoked |
| `product-architect` | subagent | 40 | `.handoff/agents/product-architect/**` | Invoked; T-102 report valid (40,444 B); T-106 review valid and blocking |
| `ui-ux-designer` | subagent | 40 | `.handoff/agents/ui-ux-designer/**` | Invoked; T-101 report valid (62,479 B); independent review pending |
| `frontend-engineer` | subagent | 32 | `.handoff/agents/frontend-engineer/**`, `frontend/**`, `web/**` | Invoked; T-105 report valid (46,625 B); independent review pending |
| `backend-engineer` | subagent | 50 | `.handoff/agents/backend-engineer/**`, `backend/**`, `api/**` | Invoked; T-106 report valid (29,927 B); review found 5 blocking corrections, revision in progress |
| `database-engineer` | subagent | 40 | `.handoff/agents/database-engineer/**` | Configured; discovered by OpenCode; not yet invoked |
| `research-data-specialist` | subagent | 30 | `.handoff/agents/research-data-specialist/**` | Invoked; T-107 report valid (27,340 B); independent review pending |
| `qa-accessibility` | subagent | 60 | `.handoff/agents/qa-accessibility/**` | Invoked; first T-104 verification was superseded by the evidence correction; re-verification in progress |
| `security-reviewer` | subagent | 40 | `.handoff/agents/security-reviewer/**` | Invoked; T-103 report valid (34,266 B); independent review pending |
| `code-reviewer` | subagent | 60 | `.handoff/agents/code-reviewer/**` | Invoked; T-104 review valid and blocking; T-104 re-review and T-102 review in progress |
| `devops-engineer` | subagent | 40 | `.handoff/agents/devops-engineer/**`, `deploy/**` | Invoked; configured; no task report yet |
| `documentation-specialist` | subagent | 40 | `.handoff/agents/documentation-specialist/**` | Invoked; configured; no task report yet |

### Shared permission posture

All specialists start with a deny-all rule and then receive only what they need:

- `read`, `glob`, `grep`, `skill` for the repository.
- Their own output directory for `edit`.
- Read-only agents get `git status` / `git diff` / `git log` and, where needed, the
  handoff validator; they do not get source edit rights.
- QA and the engineer audits get bounded `python`, `node`, `npm` or `npx` commands.
- `subagent` is not granted to specialists; they cannot recursively delegate.
- `.env*`, `data/documents/**` and `data/*.db` are denied after the broad read allow.
- `external_directory: *` is denied, so work stays inside the project/worktree unless a
  task explicitly supplies an isolated external copy to Freebuff.

These are workflow controls. They do not replace the application's server-side authz.

## 2. Master orchestrator

| Agent ID | Mode | Purpose | Status |
|---|---|---|---|
| `research-orchestrator` | primary | Overall coordination, task decomposition, agent assignment, dependency tracking, conflict resolution, integration approval, progress reporting | Configured; discovered by OpenCode; not yet invoked |
| `orchestrator` | primary | Contracts, parallel delegation, gate checks, reconciliation | Configured; available profile; not exercised as separate primary session |

The `research-orchestrator` is the designated master orchestrator for this project.
The `orchestrator` profile is available for a future primary session. Both have broad
repository access, deny secret/private-data paths, and can launch every specialist.
Neither claims that a separate orchestration server exists.

## 3. Freebuff external partner

Freebuff is **not** an OpenCode subagent and not part of the eight-agent specialist
registry. It is one external CLI agent driven by
`D:\OPEN\HAXNO_AI_Command_Center\scripts\freebuff_driver.py`.

| Capability | Reality |
|---|---|
| Independent session | One Freebuff interactive CLI run at a time |
| JSON/print API | Not available in Freebuff 0.2.38 |
| Access to OpenCode registry/tools | Not assumed; only files copied into its `--cwd` are visible |
| Phase 0.5 run | T-104 completed in 190 s, 11 tool calls; report and Freebuff chat record preserved |
| Additional run | Three real commits on the sibling `master` (`b09a74d`, `de71857`, `82be11c`) with Codebuff co-author trailers; 23 relay tests re-run green |
| Isolation | Temporary copy of public design/source files; no repository, `.env`, DB or private documents |

## 4. Discovery and configuration files

```text
.opencode/agents/research-orchestrator.md
.opencode/agents/product-architect.md
.opencode/agents/ui-ux-designer.md
.opencode/agents/frontend-engineer.md
.opencode/agents/backend-engineer.md
.opencode/agents/database-engineer.md
.opencode/agents/research-data-specialist.md
.opencode/agents/qa-accessibility.md
.opencode/agents/security-reviewer.md
.opencode/agents/code-reviewer.md
.opencode/agents/devops-engineer.md
.opencode/agents/documentation-specialist.md
.opencode/agents/orchestrator.md
```

Discovery evidence: `.handoff/evidence/agent-list.txt` and
`.handoff/evidence/agent-registry.txt` (curated copy under
`docs/multi-agent-evidence/`). The seven skill IDs are listed in
`.handoff/evidence/project-skills.txt`; skills are procedures, not agents.

## 5. Invocation rule

Use the exact ID:

```text
subagent(agent="ui-ux-designer", description="...", prompt="Task T-101 ...")
```

Do not invoke `ui-ux-designer` by asking a different agent to "act as" it; that is role
play, not a child agent. Do not list a skill as an agent. Do not claim an agent is
operational until its report and session evidence exist.

## 6. Known limitations

- The frontend/backend engineers are configured for approved code work, but Phase 0.5
  uses them for read-only implementation-readiness audits. No production UI/API code was
  changed.
- The repository's existing product stack is vanilla JS + FastAPI; React/TypeScript is
  allowed only in an approved new frontend area. The stack decision is still an owner
  decision.
- Custom primary `orchestrator` has not been exercised as a separate primary session;
  the built-in build session has exercised the same task engine and subagent tool.
- Browser rendering is not a validated routine capability yet; no screenshot evidence is
  claimed in this phase unless the test report says it was actually produced.
