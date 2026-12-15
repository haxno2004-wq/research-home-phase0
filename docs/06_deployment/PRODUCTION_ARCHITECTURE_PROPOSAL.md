# Production Architecture Proposal

**Project:** Research Intelligence & Collaboration Platform  
**Date:** 2026-12-10  
**Status:** PROPOSAL (not implemented)

## 1. Architecture Overview

The platform is a Python-based command centre with a FastAPI backend and vanilla-JS SPA frontend. No Node.js build step. No microservices. No Kubernetes. No Redis.

```
+---------------------------------------------------------------+
|                    Research Platform                          |
|                                                               |
|  +----------------+  +----------------+  +----------------+  |
|  |   Discovery    |  | Literature     |  | Manuscript     |  |
|  |   Engine       |  | Intelligence   |  | Studio         |  |
|  +----------------+  +----------------+  +----------------+  |
|                                                               |
|  +----------------+  +----------------+  +----------------+  |
|  |   Journal      |  | JournalSwitch  |  | Research       |  |
|  |   Intelligence |  |                |  | Integrity      |  |
|  +----------------+  +----------------+  +----------------+  |
|                                                               |
|  +----------------+  +----------------+  +----------------+  |
|  | Submission     |  | Publication    |  | Collaboration  |  |
|  | Manager        |  | Tracker        |  | Studio         |  |
|  +----------------+  +----------------+  +----------------+  |
|                                                               |
|  +----------------+  +----------------+  +----------------+  |
|  |   FastAPI      |  |   Static JS    |  |   SQLite/      |  |
|  |   Backend      |  |   Frontend     |  |   File Store   |  |
|  +----------------+  +----------------+  +----------------+  |
+---------------------------------------------------------------+
```

## 2. Component Responsibilities

| Component | Responsibility | Technology |
|-----------|---------------|------------|
| Discovery Engine | Crossref/OpenAlex metadata search | Python + httpx |
| Literature Intelligence | Paper understanding, citation analysis | Python |
| Manuscript Studio | Manuscript writing and editing | Python + static JS |
| Journal Intelligence | Journal evaluation and selection | Python |
| JournalSwitch | Journal switching and formatting | Python |
| Research Integrity | Similarity checks, provenance | Python |
| Submission Manager | Submission preparation tracking | Python |
| Publication Tracker | Publication status tracking | Python |
| Collaboration Studio | Real-time collaboration | Python + Yjs (proposed) |
| FastAPI Backend | API endpoints, auth, CSRF, per-user scoping | FastAPI |
| Static JS Frontend | SPA UI, served as-is | Vanilla JavaScript |

## 3. Database Model Proposal

- **SQLite** for local development (stdlib, no native DLLs)
- **PostgreSQL** for production (if required)
- Tables: users, manuscripts, research_notes, citations, journals, submissions, publications, follows, audit_log
- Per-user scoping via `user_id` on all research tables
- No fabricating papers, authors, DOIs, or citations

## 4. API Boundaries

- All API routes under `/api/`
- Per-user scoping server-side (not UI-only)
- Double-submit CSRF token for state-changing calls
- `current_user` dependency for auth
- Public routes: auth state, logout
- No journal submission automation (per project constraints)

## 5. Authentication and Authorization

- Roles: owner, administrator, editor, commenter, viewer
- First author is default owner/admin
- Editing permissions and authorship are separate
- Access control enforced on backend
- Session tokens hashed
- No user enumeration
- Throttling on login

## 6. Collaboration Architecture

- Yjs or equivalent CRDT for real-time collaboration (proposed)
- WebSocket transport (proposed)
- Persistent document updates
- Version history
- Proposed changes, review, accept/reject
- Audit records for important actions
- Git is NOT the live collaboration engine

## 7. Deployment Options

- Local development: 127.0.0.1 only (loopback)
- Production: 127.0.0.1 behind Caddy (per deployment templates)
- Caddy for TLS termination
- systemd for service management
- No 0.0.0.0 binding in local development

## 8. Estimated Development Complexity

| Area | Complexity | Notes |
|------|-----------|-------|
| Backend API | Medium | Existing FastAPI foundation |
| Frontend SPA | Medium | Existing vanilla-JS foundation |
| Collaboration | High | Yjs integration not yet implemented |
| Auth/CSRF | Low | Existing implementation |
| Research metadata | Medium | Crossref/OpenAlex integration |
| Database | Low | SQLite/PostgreSQL options |

## 9. Cost Considerations

- Zero cost: no paid hosting, paid API, or paid dependency
- Free tiers only
- Local development on existing hardware (8 GB RAM laptop)
- Small local models (≤4B) only

## 10. Technical Risks

- Windows Application Control blocks native-binary DLLs (no numpy/pandas)
- No .venv; packages installed globally
- Codex not installed
- Child sessions denied shell in current configuration
- Model provider free-usage limits can interrupt agent sessions
- No browser/render server for end-to-end testing

## 11. What Is NOT Proposed

- No microservices architecture
- No Kubernetes
- No Redis
- No paid infrastructure
- No journal submission automation
- No live trades or payments
- No scraping of Google Scholar/ResearchGate
