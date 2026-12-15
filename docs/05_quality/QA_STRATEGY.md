# QA Strategy

**Project:** Research Platform  
**Date:** 2026-12-10  
**Status:** PROPOSED

## 1. Testing Layers

| Layer | Purpose | Tool | Status |
|---|---|---|---|
| Unit testing | Individual functions/modules | pytest | VERIFIED (existing tests) |
| Integration testing | Cross-module interaction | pytest | EXISTING (test_ops.py, test_phase7.py) |
| API testing | Endpoint behavior | pytest + FastAPI TestClient | EXISTING (test_research_hub.py) |
| Database testing | Schema and queries | pytest + temp DB fixtures | EXISTING (conftest.py) |
| Authentication testing | Auth/CSRF flows | pytest | PARTIAL (existing tests) |
| Security testing | OWASP risks | Manual review | PARTIAL (security-reviewer audits) |
| End-to-end testing | Full user flows | Playwright | NOT AVAILABLE (no browser) |
| Browser testing | UI rendering | Playwright | NOT AVAILABLE (no browser) |
| Accessibility testing | Keyboard/focus/contrast | Manual + automated | PARTIAL (responsive-accessibility skill) |
| Regression testing | Prevent regressions | pytest | EXISTING |

## 2. Test Isolation

- Tests use temp-DB fixtures (`conftest.py`)
- Never point a test at `data/*.db`
- Each test creates its own isolated database

## 3. Test Requirements per Task

Every implementation task must include:
- Test requirements
- Acceptance criteria
- Actual test execution
- Actual test output
- Independent QA review

## 4. QA Independence

- QA engineer cannot approve its own implementation
- Independent code reviewer (code-reviewer) reviews builder work
- Security reviewer (security-reviewer) performs independent security audit
- Orchestrator integrates only approved changes

## 5. Test Execution Commands

```powershell
# Handoff engine tests
python -m pytest tests/test_agent_handoff.py -q

# Research Hub tests
python -m pytest tests/test_research_hub.py -q

# Full suite
python -m pytest tests/ -q

# Single test file
python -m pytest tests/test_x.py -q

# JS syntax check
node --check research_hub/static/app.js
```

## 6. Browser Testing Limitation

No browser/render server is available in this worktree. Playwright-based
end-to-end and browser testing cannot be performed until a browser environment
is provisioned. This is a documented limitation, not a gap in the test strategy.

## 7. QA Deliverables

- Test execution reports under `.handoff/agents/qa-accessibility/<task-id>.md`
- Verification evidence under `.handoff/verification/`
- Regression test results
- Accessibility audit findings

## 8. Known Limitations

- No .venv; tests run on global Python
- No browser for Playwright tests
- No dependency vulnerability scanner installed
- Model provider free-usage limits can interrupt agent sessions
