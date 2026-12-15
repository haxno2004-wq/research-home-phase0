# Codex Workflow

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10  
**Codex status:** NOT INSTALLED as standalone command

## 1. Current Status

Codex (`codex` command) is not installed on this machine. It can be fetched on demand via:

```powershell
npx --package @openai/codex codex --version
```

This returns `codex-cli 0.175.0` but requires downloading the package. Codex is not currently configured as an integrated partner.

## 2. Relationship with OpenCode

- OpenCode is the **primary orchestrator**.
- Codex is a **separate engineering partner**, not a native OpenCode subagent.
- No native OpenCode-Codex integration exists in this environment.
- Codex receives explicit tasks launched separately (via `npx` or installed CLI).
- OpenCode integrates Codex output after independent review.

## 3. Verified Capabilities

| Capability | Status | Evidence |
|------------|--------|----------|
| `codex` command available | NOT INSTALLED | `Get-Command codex` returns command not found |
| Codex via npx | FETCHABLE | `npx --package @openai/codex codex --version` returns codex-cli 0.175.0 |
| Read AGENTS.md | NOT TESTED | Codex not installed |
| Discover shared skills | NOT TESTED | Codex not installed |
| Independent read-only audit | NOT TESTED | Codex not installed |
| Execute tests | NOT TESTED | Codex not installed |

## 4. Recommended Integration Workflow (when Codex is available)

1. Owner or orchestrator launches Codex via `npx --package @openai/codex codex` or installed CLI.
2. Codex reads root `AGENTS.md` and shared skills under `.opencode/skills/`.
3. Codex performs independent read-only project audit or bounded implementation task.
4. Codex reports changed files and test results.
5. OpenCode code-reviewer reviews Codex output independently.
6. Orchestrator integrates approved changes.

## 5. Constraints

- Codex must not edit files currently being modified by OpenCode agents.
- Use isolated worktrees or branches for independent Codex work.
- OpenCode integrates Codex output only after review.
- No claim of successful Codex integration can be made until Codex is installed and tested.
