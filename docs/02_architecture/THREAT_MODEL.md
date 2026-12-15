# Threat Model

**Project:** Research Platform  
**Date:** 2026-12-10  
**Status:** PROPOSED

## 1. Assets to Protect

- Unpublished manuscripts (private by default)
- Research notes (private by default)
- Researcher identities and ORCID identifiers
- Citation and literature metadata
- User credentials and session tokens
- Audit history
- Application source code and configuration

## 2. Threat Actors

| Actor | Motivation | Capability |
|---|---|---|
| Unauthenticated user | Access private research | Network access to app |
| Authenticated user (malicious) | Access other users' data | Valid session |
| Compromised account | Escalate privileges | Stolen credentials |
| External service | Harvest research data | API access to Crossref/OpenAlex |
| Insider | Exfiltrate unpublished manuscripts | Local file system access |

## 3. Threats and Mitigations

| Threat | Asset | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| Unauthorized manuscript access | Manuscripts | High | Medium | Per-user scoping via `user_id`, backend enforcement |
| Session hijacking | Session tokens | High | Low | Hashed session tokens, short expiry, CSRF protection |
| Privilege escalation | User data | High | Low | Role-based access control, first-author ownership |
| SQL injection | Database | High | Low | Parameterised queries, no dynamic SQL |
| CSRF on state-changing calls | User actions | Medium | Medium | Double-submit CSRF token on all state-changing `/api/` calls |
| XSS | User data | Medium | Low | Output encoding, CSP headers |
| File upload malware | Storage | Medium | Low | File type validation, size limits, safe naming |
| Secret exposure | Credentials | High | Low | `.env*` denied to agents, no secrets in config |
| Private data exfiltration | Manuscripts | Critical | Low | Documents never leave machine; only public identifiers to external APIs |
| Similarity score misinterpretation | Research integrity | Medium | Medium | Label as estimates, not plagiarism verdicts |

## 4. Security Controls

### Authentication
- Secure password hashing
- Session management with expiry
- Login throttling
- No user enumeration

### Authorization
- Role-based access control (owner, administrator, editor, commenter, viewer)
- Backend enforcement of all access decisions
- Prevention of insecure direct object references

### API Security
- CSRF protection (double-submit token)
- Request validation
- Error handling without information leakage
- Secure response headers

### File Security
- File type validation
- File size limits
- Safe file naming
- Private storage with access checks
- Download authorization

### Database Security
- Parameterised queries
- Least privilege
- Sensitive data handling
- Secure backups
- Audit logging

### Infrastructure Security
- Environment variable management
- Secret protection (`.env*` denied to agents)
- Git ignore rules for secrets
- Dependency vulnerability checks
- Loopback-only binding in development

## 5. Security Reviewer Role

The security-reviewer agent is **read-only** by default. It can inspect but cannot
modify application files. Security remediation requires an explicitly approved task.

## 6. Limitations

- No live penetration testing performed
- No browser-based security testing (no render environment)
- No dependency vulnerability scanning tool installed
- Threat model is proposed, not validated against a running application
