# Security Baseline

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10

## 1. Secret Handling

- `.env.example` exists as a template (no real secrets committed)
- `.env` is not present in the repository (gitignored)
- `.gitignore` includes `.env*` patterns
- Agent permissions deny reading `.env` and `.env.*` files
- No API keys, tokens, or credentials in agent configuration files
- Deployment templates use `.env.example` files only

## 2. Environment Files

| File | Status | Notes |
|------|--------|-------|
| `.env.example` | Present | Template only, no secrets |
| `caddy.env.example` | Present | Deployment template |
| `haxno.env.example` | Present | Deployment template |
| `.env` | Absent | Not committed, not present |
| `config.example.json` | Present | Ops Desk template |

## 3. Git Ignore Rules

`.gitignore` (405 bytes) covers standard exclusions. Agent configurations explicitly deny:
- `.env` and `.*` env files
- `data/documents/**`
- `data/*.db`
- `external_directory: *` (denied for specialists)

## 4. Agent Permissions

| Agent | Read | Edit | Shell | External Dir | Secret Access |
|-------|------|------|-------|--------------|---------------|
| orchestrator | allow | allow | allow | ask | denied |
| product-architect | allow | own dir only | git only | denied | denied |
| ui-ux-designer | allow | own dir only | git only | denied | denied |
| frontend-engineer | allow | own dir + frontend | git only | denied | denied |
| backend-engineer | allow | own dir + backend/api | git/python | denied | denied |
| research-data-specialist | allow | own dir only | none | denied | denied |
| qa-accessibility | allow | own dir only | git/python | denied | denied |
| security-reviewer | allow | own dir only | git only | denied | denied |
| code-reviewer | allow | own dir only | git only | denied | denied |
| devops-engineer | allow | own dir + deploy | git/python/node/npm | denied | denied |
| documentation-specialist | allow | own dir + docs | git only | denied | denied |

All specialists start with deny-all, then receive only what they need.

## 5. Private Research Document Storage

- Unpublished manuscripts private by default
- Research notes private by default
- `data/documents/**` denied to all agents
- `data/*.db` denied to all agents
- Documents, manuscripts and extracted text never leave the machine
- Only DOIs/ISSNs/public identifiers go to Crossref, OpenAlex, DOAJ, ORCID

## 6. Production Deployment Permissions

- No 0.0.0.0 binding in local development (loopback only: 127.0.0.1)
- Deployment templates keep app on 127.0.0.1 behind Caddy
- No host or credentials assumed in templates
- No credentials or hosts invented
- systemd services, Caddy TLS, nightly backup — templates only, not executed

## 7. Data Access Boundaries

- Per-user scoping enforced server-side via `user_id`
- State-changing API calls need double-submit CSRF token
- Auth via `current_user` dependency (401 for no session)
- CSRF rejection is 403 JSONResponse
- `CSRF_EXEMPT` limited to setup/login/register routes
- Public routes include `GET /api/auth/state` and `POST /api/auth/logout`

## 8. Dependency Security

- requirements.txt is deliberately tiny: apscheduler, fastapi, uvicorn, pytest, pypdf, httpx
- No numpy/pandas or native-binary packages (Windows Application Control blocks DLLs)
- No paid services without approval
- No unnecessary infrastructure (Redis, Kafka, separate orchestration server)

## 9. Destructive Scripts

- `scripts/clean_test_rows.py` — test cleanup only
- `scripts/backup.py` — backup utility
- `deploy/backup.py` — deployment backup
- No destructive scripts found in agent-accessible paths

## 10. Known Security Limitations

- No .venv; Python packages installed globally
- Codex not installed (independent security review not available)
- Child sessions denied shell (limits independent verification)
- Model provider free-usage limits can interrupt agent sessions
- No browser/render server for visual security checks
- `DATA_SOURCES.md:58` quota wording flagged as needing update (broad fallback allows 3 calls, not 2)

## 11. Compliance with Project Constraints

- Zero cost: no paid hosting, API, or dependency
- Stdlib-first Python
- Honesty over completeness: unknown data shown as "unknown"
- Privacy: documents never leave the machine
- No automation of legal risk: no journal submission, no live trades
- Loopback only until deployment
