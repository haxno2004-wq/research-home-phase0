---
name: Secure collaboration
description: Review authentication, object-level authorisation, private manuscripts, collaboration membership, CSRF, uploads and secret handling.
---

# Secure collaboration

Use when a change touches identity, private documents, collaboration, uploads, API
authorisation, audit logs or configuration.

## Threat checklist

1. **Authentication:** opaque sessions, expiry/revocation, password hashing, throttling.
2. **Object-level authorisation:** every read/write filters by the authenticated
   `user_id` on the server. A UI-hidden button is not access control.
3. **Collaboration:** membership is checked server-side for each manuscript/project;
   inviting, removing and role changes are audited. No client-supplied role is trusted.
4. **Private manuscripts:** files live outside the web root, are served only through an
   authenticated download path, and never appear in logs, prompts or external calls.
5. **CSRF/state changes:** mutating endpoints require the project's double-submit token
   and an authenticated principal. Do not weaken it for tests or convenience.
6. **Uploads:** validate type, size, path and storage location; reject traversal and
   executable content; keep a SHA-256 record.
7. **Secrets:** read from environment configuration, never source, reports or agent
   prompts. If a secret is found, do not print it; redact and report the location.
8. **Failure handling:** deny by default; do not reveal whether another user's object
   exists; log security events without private content.

## Review output

For each finding state severity, `path:line`, the trust boundary crossed, a concrete
exploit/reproducer, and the smallest safe remediation. Separate blockers from hardening
suggestions. Do not edit builder files; hand the finding back. A security fix is not
"verified" until an independent verifier has tested the relevant negative cases.
