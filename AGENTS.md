# AGENTS.md

Instructions for OpenCode agents working in this repo (Research Platform).
Read this file before your first edit. It describes the project, the hard constraints,
the multi-agent environment, and how agents share work without overwriting each other.

## 0. Product Vision

**Research Platform** — an independent research lifecycle and intelligence platform,
separate from the HAXNO company brand.

Research idea
→ Literature discovery
→ Research understanding
→ Manuscript development
→ Research integrity
→ Journal selection
→ Manuscript formatting
→ Submission management
→ Publication tracking.

Core modules:

1. Discovery Engine
2. Literature Intelligence
3. Manuscript Studio
4. Journal Intelligence
5. JournalSwitch
6. Research Integrity
7. Submission Manager
8. Publication Tracker
9. Research Collaboration Studio

## 1. Multi-Agent Environment

### Orchestrator

OpenCode is the **sole master orchestrator**. It owns project planning, task
decomposition, agent assignment, dependency management, parallel execution,
integration, review coordination, QA verification, security verification,
documentation, and final reporting.

### Specialist agents (OpenCode subagents)

| Agent ID | Role | Permissions |
|---|---|---|
| `research-orchestrator` | Overall coordination, task decomposition, integration | Primary, broad |
| `product-architect` | Product requirements, system architecture | Subagent, read-only sources |
| `ui-ux-designer` | Academic UX, design system, responsive UI | Subagent, own output dir |
| `frontend-engineer` | React/Next.js/TypeScript frontend | Subagent, own output dir + frontend |
| `backend-engineer` | Python/FastAPI APIs, auth, business logic | Subagent, own output dir + backend/api |
| `database-engineer` | SQLite/PostgreSQL schema, migrations, integrity | Subagent, own output dir |
| `research-data-specialist` | Crossref/OpenAlex, metadata, provenance | Subagent, read-only sources |
| `qa-accessibility` | Testing, regression, accessibility | Subagent, own output dir + bounded test commands |
| `security-reviewer` | Security audit, OWASP, privacy | Subagent, **READ-ONLY** |
| `code-reviewer` | Independent code review | Subagent, **READ-ONLY** |
| `devops-engineer` | Dev environments, CI/CD, deployment | Subagent, own output dir + deploy |
| `documentation-specialist` | Technical docs, architecture records | Subagent, own output dir + docs |

### Optional external partner

Freebuff may assist with independent tasks when its integration is available and
useful. It is **not** a required dependency. OpenCode remains fully operational
without Freebuff.

### Excluded

Codex is explicitly excluded. Do not install, configure, invoke, or depend on Codex.

## 2. Hard Constraints

1. **Zero cost.** No paid hosting, paid API, or paid dependency. Free tiers only.
2. **Stdlib-first Python.** `requirements.txt` is deliberately tiny (apscheduler,
   fastapi, uvicorn, pytest, pypdf, httpx). Never add numpy/pandas or any native-binary
   package — Windows Application Control blocks their DLLs.
3. **8 GB RAM laptop.** One job at a time; small local models (≤4B) only.
4. **Honesty over completeness.** Unknown data shown as "unknown"/"unavailable", never
   invented, never estimated silently. Demo rows flagged `DEMO DATA — NOT REAL`.
5. **Privacy.** Documents, manuscripts and extracted text never leave the machine. Only
   DOIs/ISSNs/public identifiers go to Crossref, OpenAlex, DOAJ, ORCID.
6. **No automation of legal risk:** no journal submission, no live trades, no payments,
   no scraping of Google Scholar/ResearchGate.
7. **Loopback only** until deployment. Never bind 0.0.0.0 in local development.
8. **Codex excluded.** Do not install, configure, or invoke Codex.

## 3. Active Model

Intended primary model: **Nemotron 3.5 Super VL 120B-A12B**.

Actual verified model (from session database): `deepseek-v4.1-flash-free`
(providerID: `opencode`). Nemotron 3.5 Super VL was **not verified** in this
environment. Report this discrepancy; do not silently change it.

## 4. Repository Structure

- `research_hub/` — FastAPI backend + vanilla-JS SPA (port 8001)
- `dashboard/` — stdlib dashboard (port 8501)
- `api/` — optional FastAPI service (port 8000)
- `core/` — plugin hub
- `modules/` — five modules (content, digital_products, income, research_saas, trading)
- `ops/` — Ops Desk CLI
- `scripts/` — build and utility scripts
- `tests/` — test suite
- `docs/` — documentation
- `deploy/` — deployment templates (not executed)
- `data/` — sample data only

No `.venv` present. Python packages installed globally.

## 5. Task Lifecycle

PLANNED → ASSIGNED → IN_PROGRESS → REVIEW → VERIFICATION → APPROVED
plus BLOCKED, FAILED, NEEDS_REVISION, CANCELLED.

Every task must include: unique ID, objective, assigned agent, priority,
dependencies, inputs, allowed files, restricted files, expected deliverables,
acceptance criteria, required tests, current status, review outcome.

Handoff structure under `.handoff/`: tasks/, reviews/, verification/,
failures/, decisions/, agents/, specs/, evidence/.

Engine: `scripts/agent_handoff.py` (stdlib-only task contract engine).

## 6. Coding Conventions

- Tests are temp-DB isolated (`conftest.py` fixtures). Never point a test at
  `data/*.db`.
- Per-user scoping is server-side. Any new research table or endpoint must filter by
  the authenticated `user_id`; state-changing API calls need the double-submit CSRF
  token.
- Schema changes go through `research_hub/db.py` migrations and are additive; the live
  DB in `data/` must not be hand-edited.
- No Node build step — `research_hub/static/` is served as-is (check JS with
  `node --check research_hub/static/app.js` after edits).
- Never add numpy/pandas or native-binary packages.
- Commit messages follow existing style: `Phase N: <scope> (vX.Y.Z)`.

## 7. Security Policies

- Unpublished manuscripts and research notes are private by default.
- Backend permissions are mandatory; per-user scoping enforced via `user_id`.
- Authorship and editing rights are separate.
- First author/admin controls project access.
- Maintain audit history for important actions.
- Similarity scores must not be presented as plagiarism verdicts.
- Never fabricate papers, authors, DOIs, citations, journal metrics, or acceptance rates.
- `.env*`, `data/documents/**`, `data/*.db` denied to agents.
- Security reviewers and code reviewers are read-only.

## 8. Testing Requirements

- Unit, integration, API, database, authentication, security, end-to-end,
  browser, accessibility, and regression testing.
- Pytest for Python backend tests.
- Playwright for browser automation (only where a browser/render environment exists).
- Every implementation task must include test requirements, acceptance criteria,
  actual test execution, actual test output, and independent QA review.
- QA engineer cannot approve its own implementation.

## 9. Git and Branch Conventions

- No direct production deployment. No automatic push. No destructive reset.
- No force push. No overwriting user changes. No merging unreviewed work.
- No committing without approval.
- Use Git worktrees or branches for parallel implementation where appropriate.
- Never let two agents edit the same file simultaneously.
- Run `git status` before every edit.

## 10. Review and Approval Procedure

- Builders cannot approve their own work.
- Independent reviewer must not be the original builder.
- Security reviewers are read-only.
- QA independently verifies implementation.
- Orchestrator integrates only approved changes.
- Failed tasks must be documented with reasons.
- Human approval required for production deployment.

## 11. Prohibited Actions

- Do not install, configure, or invoke Codex.
- Do not upload unpublished manuscripts, research datasets, secrets, or private
  documents to external services.
- Do not begin full application development until the multi-agent environment passes
  acceptance tests.
- Do not claim a feature is working merely because a configuration file exists.
- Do not invent test results, agent executions, or version numbers.
- Do not expose credentials or secrets.

## 12. Commands

```powershell
# Agent discovery
opencode agent list

# Handoff task engine
python scripts/agent_handoff.py status
python scripts/agent_handoff.py validate

# Test suite (handoff engine)
python -m pytest tests/test_agent_handoff.py -q

# Research Hub tests (global Python, no .venv)
python -m pytest tests/test_research_hub.py -q

# JS syntax check
node --check research_hub/static/app.js

# Freebuff version
freebuff --version
```
