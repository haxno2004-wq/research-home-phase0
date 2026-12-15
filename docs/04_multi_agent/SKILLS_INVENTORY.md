# Skills Inventory

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10  
**Source:** .opencode/skills/ (OpenCode-native project skills)

## 1. Installed Skills (7)

| Skill | Repository | Directory | SKILL.md | OpenCode Discovery | Codex Discovery | Status |
|-------|-----------|-----------|----------|-------------------|-----------------|--------|
| Multi-agent orchestration | Internal | .opencode/skills/multi-agent-orchestration/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Research UI design | Internal | .opencode/skills/research-ui-design/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Research data integrity | Internal | .opencode/skills/research-data-integrity/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Secure collaboration | Internal | .opencode/skills/secure-collaboration/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Responsive accessibility | Internal | .opencode/skills/responsive-accessibility/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Visual regression review | Internal | .opencode/skills/visual-regression-review/ | Yes | VERIFIED | NOT TESTED | VERIFIED |
| Editorial frontend | Internal | .opencode/skills/editorial-frontend/ | Yes | VERIFIED | NOT TESTED | VERIFIED |

All skills are OpenCode-native project skills. Codex discovery is NOT TESTED because Codex is not installed.

## 2. Skill Details

### Multi-agent orchestration
- **Purpose:** Decompose work into isolated task contracts, delegate in parallel, enforce review/verification, reconcile evidence.
- **When to use:** More than one agent or worktree involved, or when a task needs independent review/verification gate.
- **SKILL.md:** .opencode/skills/multi-agent-orchestration/SKILL.md (3,827 bytes)

### Research UI design
- **Purpose:** Research-oriented UX, design system, typography, layout, user journeys, responsive behaviour.
- **When to use:** UI design tasks for the research platform homepage and components.
- **SKILL.md:** .opencode/skills/research-ui-design/SKILL.md (2,336 bytes)

### Research data integrity
- **Purpose:** Validate academic metadata, identifiers and provenance across Crossref, OpenAlex, DOAJ, ORCID.
- **When to use:** Research metadata integration and data quality tasks.
- **SKILL.md:** .opencode/skills/research-data-integrity/SKILL.md (1,777 bytes)

### Secure collaboration
- **Purpose:** Review authentication, authorisation, private manuscripts, collaboration permissions, CSRF, uploads, secret handling.
- **When to use:** Security and privacy review tasks.
- **SKILL.md:** .opencode/skills/secure-collaboration/SKILL.md (1,905 bytes)

### Responsive accessibility
- **Purpose:** Verify web interface at defined viewports with keyboard, focus, contrast, semantics and reduced-motion checks.
- **When to use:** Accessibility and responsive design audits.
- **SKILL.md:** .opencode/skills/responsive-accessibility/SKILL.md (1,943 bytes)

### Visual regression review
- **Purpose:** Capture, compare and document visual evidence for UI changes.
- **When to use:** UI change verification and visual testing.
- **SKILL.md:** .opencode/skills/visual-regression-review/SKILL.md (1,762 bytes)

### Editorial frontend
- **Purpose:** Implement editorial research interfaces with semantic HTML, disciplined CSS layers, responsive behaviour.
- **When to use:** Frontend implementation for editorial research interfaces.
- **SKILL.md:** .opencode/skills/editorial-frontend/SKILL.md (2,109 bytes)

## 3. Skills Not Installed

The following skills were considered but not installed (no verified source or not applicable):

| Skill | Source considered | Reason not installed |
|-------|-------------------|---------------------|
| Brainstorming | obra/superpowers | Not in OpenCode skills.sh catalogue; no verified installation command |
| Frontend design | anthropics/skills | Not in OpenCode skills.sh catalogue; existing research-ui-design covers this |
| React/Next.js | mattpocock/skills | Not applicable — project is Python/FastAPI + vanilla JS, no Node build step |
| TypeScript | — | Not applicable — project uses vanilla JavaScript |
| TDD | mattpocock/skills | Not in OpenCode skills.sh catalogue; existing test suite covers this |
| Systematic debugging | obra/superpowers | Not in OpenCode skills.sh catalogue |
| Web app testing | github/awesome-copilot | Not in OpenCode skills.sh catalogue; pytest covers this |
| Accessibility | — | Covered by responsive-accessibility skill |
| Security review | getsentry/skills | Not in OpenCode skills.sh catalogue; existing secure-collaboration covers this |
| Code review | — | Covered by code-reviewer agent |
| Documentation | — | Covered by documentation-specialist agent |
| Software architecture | — | Covered by product-architect agent |

## 4. Verification Method

OpenCode discovery verified via `opencode agent list` and skill directory inspection. All 7 skills have SKILL.md files and are referenced in the OpenCode configuration (opencode.jsonc external_directory allow rules).
