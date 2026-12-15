# Project Baseline Audit

**Audit date:** 2026-12-10  
**Project root:** D:\OPEN\research-home-phase0  
**Audited by:** Master Orchestrator (OpenCode)

## 1. Operating System

- Windows 10 Home Single Language 2009, build 26100.1.amd64fre, 64-bit
- PowerShell available

## 2. Installed Tools (verified via terminal commands)

| Tool | Version | Location | Status |
|------|---------|----------|--------|
| OpenCode | 1.19.6 | C:\Users\HAXNO\AppData\Roaming\npm\opencode.ps1 | VERIFIED |
| Freebuff | 0.2.38 | C:\Users\HAXNO\AppData\Roaming\npm\freebuff.ps1 | VERIFIED |
| Node.js | v24.19.0 | C:\Program Files\nodejs | VERIFIED |
| npm | 12.0.2 | C:\Program Files\nodejs | VERIFIED |
| Python | 3.14.7 | Global (no .venv in project) | VERIFIED |
| Git | 2.55.0.windows.3 | Global | VERIFIED |
| Codex | Not installed | N/A | EXCLUDED |
| dotnet | Not installed | N/A | NOT INSTALLED |
| Next.js | Not installed | N/A | NOT INSTALLED |
| PostgreSQL | Not installed | N/A | NOT INSTALLED |

Codex is explicitly excluded per project mandate. Do not install, configure, or invoke.

## 3. Active Model

Intended primary model: **Nemotron 3.5 Super VL 120B-A12B**.

Actual verified model (from session database): `deepseek-v4.1-flash-free`
(providerID: `opencode`). Nemotron 3.5 Super VL was **not verified** in this
environment. No Nemotron configuration found in `opencode.jsonc`.

**Discrepancy reported.** Do not silently change the model.

## 4. Project Structure

**Project type:** Python command centre (Research Platform / HAXNO Research Hub)  
**Framework:** FastAPI + vanilla-JS SPA  
**Main app:** research_hub/ on port 8001  
**Dashboard:** dashboard/ on port 8501  
**Optional API service:** api/ on port 8000  
**Plugin hub:** core/  
**Modules:** modules/ (content, digital_products, income, research_saas, trading, _template)  
**Ops:** ops/ (Ops Desk CLI)  
**Sentinel:** research_hub/sentinel.py

**Top-level directories:**
- api/, branding/, core/, dashboard/, data/, deploy/, design/, docs/, logs/, modules/, ops/, outputs/, research_hub/, scripts/, tests/

**Key files:**
- AGENTS.md (project instructions — updated for multi-agent environment)
- ARCHITECTURE.md (architecture and data model)
- PROJECT_STATUS.md (authoritative state)
- CHANGELOG.md
- requirements.txt (stdlib-first Python: apscheduler, fastapi, uvicorn, pytest, pypdf, httpx)
- .env.example (template, no secrets committed)
- .gitignore

**No .venv directory present.** Tests must use global Python or a venv created separately.

## 5. Existing Application

**research_hub/** (49KB app.py):
- account.py, auth.py, db.py, literature.py, homefeed.py, orcid.py, similarity.py
- integrity.py, journals.py, documents.py, extract.py, sentinel.py
- storage.py, submissions.py, textproc.py, textstore.py, writing.py
- sources/ (base.py, crossref.py, doaj.py, openalex.py)
- static/ (app.js, index.html, style.css)

**Core:** ai_router.py, config.py, database.py, hub.py, init_db.py, registry.py, scheduler.py, task_runner.py

**API:** main.py

**Dashboard:** app.py

**Modules:** content, digital_products, income, research_saas, trading, _template

**Ops:** cli.py, config.py, http.py, master.py, models.py, notify.py, report.py, runner.py, store.py, triage.py

**Tests:** 21 test files including test_agent_handoff.py, test_research_hub.py, test_ops.py, test_orcid.py, test_freebuff_driver.py, test_deploy_*, and others

No Node build step; research_hub/static/ is served as-is.

## 6. OpenCode Configuration

**Agents discovered (12):**

| Agent ID | Mode | Status |
|---|---|---|
| `research-orchestrator` | primary | Configured; discovered; not yet invoked |
| `orchestrator` | primary | Configured; available; not exercised as separate session |
| `product-architect` | subagent | Invoked; T-102 report valid |
| `ui-ux-designer` | subagent | Invoked; T-101 report valid |
| `frontend-engineer` | subagent | Invoked; T-105 report valid |
| `backend-engineer` | subagent | Invoked; T-106 report valid |
| `database-engineer` | subagent | Configured; discovered; not yet invoked |
| `research-data-specialist` | subagent | Invoked; T-107 report valid |
| `qa-accessibility` | subagent | Invoked; T-104 verification completed |
| `security-reviewer` | subagent | Invoked; T-103 report valid; auth/CSRF audit completed |
| `code-reviewer` | subagent | Invoked; T-102/T-104 review completed; 80-route audit completed |
| `devops-engineer` | subagent | Configured; discovered; no task report yet |
| `documentation-specialist` | subagent | Configured; discovered; no task report yet |

**Skills installed (7):**
1. editorial-frontend
2. multi-agent-orchestration
3. research-data-integrity
4. research-ui-design
5. responsive-accessibility
6. secure-collaboration
7. visual-regression-review

All skills have SKILL.md files present.

## 7. Handoff System

- scripts/agent_handoff.py — EXISTS (stdlib-only task contract engine)
- .handoff/ — EXISTS with tasks/, reviews/, verification/, failures/, decisions/, agents/, specs/, evidence/
- Task lifecycle: PLANNED → ASSIGNED → IN_PROGRESS → REVIEW → VERIFICATION → APPROVED, plus BLOCKED, FAILED, NEEDS_REVISION, CANCELLED
- Handoff tests: 8 passed (python -m pytest tests/test_agent_handoff.py -q)

## 8. Existing Problems / Limitations

- **Model discrepancy:** Nemotron 3.5 Super VL not verified; active model is deepseek-v4.1-flash-free
- No .venv; Python packages installed globally
- Codex explicitly excluded (not installed)
- No Next.js, PostgreSQL, or dotnet
- No browser/render server available in this worktree
- No database file (data/research_hub.db absent)
- Child sessions denied shell access in current configuration
- Free usage limits on model provider can interrupt agent sessions

## 9. Recommended Next Steps

1. Create .venv and install requirements.txt into it
2. Resolve model discrepancy (verify Nemotron or document actual model)
3. Run real delegation tests with research-orchestrator and database-engineer
4. Run full test suite in isolated venv
5. Document production architecture and security baseline
