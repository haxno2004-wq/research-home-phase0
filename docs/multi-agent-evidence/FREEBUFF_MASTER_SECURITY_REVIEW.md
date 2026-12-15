# Security review — auth, session and request surface

Date: 2026-12-09 · Reviewer: Freebuff · Scope: static review only
Status: **pass with three findings**, none of them a broken control. No live
attack was run, no TLS terminator was exercised, and nothing was deployed.

This is one bounded pass, not the full OWASP Top 10 audit. What it covers and
what it does not is listed below, so the result cannot be quoted as more than
it is.

## What was read

| File | Lines | What it decides |
|---|---|---|
| `research_hub/auth.py` | 1–539 | Password hashing, sessions, invites, login/registration throttling, CSRF helpers, audit |
| `research_hub/app.py` | 30–145, 330–400 | Security headers, CSRF middleware, session cookie, login handler, request models |
| `deploy/Caddyfile` | all | Proxy headers, compression, body limits |
| `deploy/haxno.env.example`, `deploy/README.md` | relevant lines | `RH_TRUST_PROXY` contract |

## Positive controls observed

These were checked against the code, not assumed:

- **Passwords**: `hashlib.scrypt` with a per-user 16-byte salt, parameters
  pinned in the stored string (`scrypt$16384$8$1$…`), comparison with
  `hmac.compare_digest` (`auth.py:57–77`). No plaintext or reversible form is
  stored anywhere.
- **Sessions**: tokens from `secrets.token_urlsafe(32)`; only the SHA-256 digest
  is persisted, so a database copy holds no usable cookie (`auth.py:462–499`).
  Expiry and revocation are checked on every request; logout revokes, and a
  password reset revokes every session for that user.
- **CSRF**: double-submit on every state-changing `/api/` call while a session
  cookie is present, compared with `compare_digest`; it fails closed when the
  cookie is absent (`app.py:90–103`, `auth.py:452–455`).
- **No user enumeration at sign-in**: unknown user and wrong password return the
  same 401 text (`app.py:368–382`).
- **Throttling exists**: 5 failures per identifier+IP per 15 minutes on login,
  10 registration attempts per IP per hour (`auth.py:384–430`).
- **Invites**: single use, enforced by a conditional `UPDATE … WHERE used_by = ''
  AND revoked_at = ''` inside the same transaction as the user insert, so a race
  cannot consume a code twice and a failed registration does not burn it
  (`auth.py:304–350`).
- **Headers**: CSP with `script-src 'self'`, `frame-ancestors 'none'`,
  `nosniff`, `DENY`, `no-referrer`, restrictive Permissions-Policy; HSTS only
  when the request is HTTPS (`app.py:50–61, 105–113`).
- **Proxy trust is explicit**: `X-Forwarded-For` and `X-Forwarded-Proto` are
  honoured only with `RH_TRUST_PROXY=1` (`app.py:75–88`), and the deploy env
  example sets it because Caddy is the only listener.
- **Admin actions are audited** with actor, target, detail and IP
  (`auth.py:352–369`).

## Findings

### F1 — No request-body or password-length cap (moderate, availability)

`LoginIn.password` and `RegisterIn.password` are plain `str` with no
`max_length` (`app.py:128–140`), `hash_password` enforces a **minimum** length
only (`auth.py:57–59`), and the `Caddyfile` sets no `request_body` limit. An
unauthenticated `POST /api/auth/login` with a very large JSON body therefore has
to be buffered and parsed in memory before any check runs. On the 8 GB target
machine that is a cheap way to exhaust a process.

Fix: add `max_length` (password 1024, username 32, email 320), add
`request_body { max_size 64KB }` for the auth routes in Caddy, and test that a
1 MB password is rejected with 422.

### F2 — Login throttle is per identifier+IP only (moderate)

`_attempt_key` builds `login|<identifier>|<ip>` (`auth.py:384–386`), so a single
IP gets 5 attempts **per identifier** and can pick a new identifier for each
attempt — random usernames, the same account by username and by email, or a
spray across known names. Each attempt costs one scrypt hash and one database
write, so the protection does not bound the work one client can demand, and
password spraying is not slowed.

Fix: keep the existing counter and add a per-IP counter across all identifiers
(for example 30 attempts per hour), with a test.

### F3 — `RH_TRUST_PROXY` is load-bearing and silent when missing (low, deployment)

`_is_https` and `_client_ip` both depend on `RH_TRUST_PROXY=1` (`app.py:75–88`).
Behind Caddy without it: session and CSRF cookies are issued without `Secure`
even over TLS, and every client collapses to `127.0.0.1` as the throttle IP —
so five failed logins from anyone lock a real user out for 15 minutes. The
README documents the flag, but a missing flag produces no error.

Fix: log a startup warning when the app is not bound to loopback while
`RH_TRUST_PROXY` is unset, and add the flag to the staging smoke checklist
assertions rather than a comment.

## Not covered by this pass

- Injection across the other 7 400 lines (`submissions.py`, `documents.py`,
  `literature.py`, `similarity.py`, `writing.py`, `storage.py`) — SQL use was
  only spot-checked in `auth.py`, where every statement is parameterised and the
  one dynamic `SET` clause is built from a whitelist of column names.
- Cross-site scripting in `research_hub/static/app.js` (a DOM sink review is a
  separate pass).
- SSRF beyond the two known egress points: `orcid.fetch_works` builds its URL
  from an iD that is normalised and checksum-validated first (`orcid.py:24,
  44, 76, 225`), and `sentinel.py:163` probes a configured loopback URL.
- Dependency CVEs, TLS/HSTS behaviour in a real browser, and anything
  runtime: no request was sent to the app during this review.

## Order of work

1. F1, because it is unauthenticated and the cheapest to exploit.
2. F2, same session, one extra counter.
3. F3, with the staging smoke, since it only matters once TLS exists.

Findings F1–F3 are recorded on `HANDOFF.md` for the implementing agent; this
document does not change any application code.
