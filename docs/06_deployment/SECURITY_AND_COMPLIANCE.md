# SECURITY_AND_COMPLIANCE

Honest current state — do not claim production compliance until Phase 9 review.

## Implemented today

- **Session authentication (Phase 2)**: first-run setup creates the local
  administrator; passwords hashed with stdlib scrypt (random salt, constant-time
  verification); sessions are opaque tokens stored only as SHA-256 digests;
  HttpOnly + SameSite=Lax cookie; 7-day expiry; logout revokes; password change
  revokes other sessions; expired sessions are purged on login. Login accepts
  username or email (case-insensitive email match); **no outbound email is
  sent** and no ORCID OAuth tokens are stored. Every /api endpoint except the
  auth endpoints requires a valid session (401 otherwise).
- **Multi-user security (Phase 7, v0.9.6)**: after first-run setup, registration
  is **invite-only** — one-time codes are hashed at rest, expire after 7 days by
  default and are revocable. Admin/researcher roles; admin console for invites,
  roles, password resets and the audit log; the last administrator cannot be
  demoted or deleted while other accounts exist. Papers/events,
  documents/versions, extracted text, library items, comparison matrices,
  similarity runs, declarations, submission packs, follows, ORCID imports and
  API usage are scoped server-side by `user_id`; cross-user reads and writes are
  refused. State-changing API calls require a double-submit CSRF token
  (`rh_csrf` cookie + `X-CSRF-Token`; setup, login and invite registration are
  the only exempt paths). Login is throttled at 5 failures per 15 minutes per
  identifier + IP and registration at 10 attempts/IP/hour. CSP,
  `X-Frame-Options: DENY`, nosniff, no-referrer and a permissions policy are
  sent on every response; HSTS and Secure cookies are added when the request is
  HTTPS. Signed-in users can export a local ZIP (`data.json` + every stored
  document version) and delete their account after confirming their password;
  admin audit rows are retained as security records without manuscript content.
  No email is sent: invite codes and temporary passwords are shown once to the
  administrator for manual sharing.
- **Authenticated actor on every record**: paper events store the signed-in
  username; the client cannot forge attribution.
- **Document upload hardening (Phase 2)**: extension whitelist
  (pdf/docx/doc/txt/md/tex/csv/bib/rtf/zip), magic-byte sniffing (renamed
  executables rejected), 25 MB cap, sha256 duplicate rejection, storage outside
  all web-served directories, downloads only through authenticated endpoints,
  versioned files removed on document deletion, path-traversal-resistant
  filename handling.
- **Loopback-only binding** (127.0.0.1) for all three services; nothing exposed to LAN.
- **Parameterised SQL everywhere** (no string-built queries with user input).
- **XSS-escaped frontend**: every rendered user value passes an HTML-escape helper.
- **Secrets only via `.env`** (git-ignored); API keys never sent to frontend code.
- **CORS not opened** (same-origin only, by absence of configuration).
- **Delete is explicit + confirmed** in the UI; history rows cascade with their paper.
- **Demo-data isolation**: `is_demo` flag, banner labelling, clear-removes-demo-only.
- **Verified external sources (Phase 3)**: verification transmits **only the
  paper's DOI** (plus a venue ISSN for the DOAJ check) to Crossref, OpenAlex
  and DOAJ over HTTPS, identifying the client honestly (User-Agent + contact
  address). Uploaded manuscripts and documents are **never transmitted** to
  any provider. Retrieved metadata is stored locally with source + retrieval
  date; provider terms were verified before integration (DATA_SOURCES.md).
- **Journal Finder (Phase 3 part 2)**: transmits **only two locally-derived
  two-word search phrases** (e.g. "deep learning") to DOAJ and OpenAlex — the
  full title/abstract/keywords, extra pasted text, filed documents and the
  user's identity are never sent. Derived terms are computed locally with the
  stdlib (no AI). One recommendation run per paper is stored locally with its
  queries and retrieval date; re-running replaces it, and it is deleted with
  the paper.
- **Literature & Integrity local processing (Phase 4b)**: text extraction
  (DOCX/TXT-family/PDF), similarity, writing-quality indicators and authorship
  declarations all run in-process on this machine. Extracted text is stored in
  local SQLite keyed to the document version and is never sent to any AI or
  storage provider. Discover sends only the user-typed search phrase to
  Crossref/OpenAlex, caches responses for 24 hours and enforces a
  30/provider/user/day live-call cap. Comparison matrices and libraries are
  user-owned local records; declarations are append-only with the
  authenticated username and a timestamp, and are explicitly labelled as
  unverified attestations.
- **No AI detector / humanizer pipeline (Phase 4b)**: the writing report is
  deterministic and contains no model inference; the product does not rewrite
  text to evade detection. Drafts remains a post-beta placeholder.
- **Research Home + private follows (Phase 4c)**: Latest-in-field queries send
  only up to two locally derived two-word phrases to OpenAlex; Following sends
  only the stable OpenAlex author IDs on the user's private list. No papers,
  abstracts, library records or files are transmitted. Follow rows are local,
  user-scoped and capped at 20; there are no public profiles, follower counts,
  likes, comments or posting in the beta. Google Scholar and ResearchGate are
  not scraped. Feed records are provider metadata with source + retrieval date;
  impossible dates, retractions, datasets and non-articles are dropped rather
  than displayed as "latest".
- **Sentinel watchdog (Phase 4e, v0.9.2)**: runs outside the web process and is
  deterministic. `GET /healthz` is unauthenticated but exposes only service
  status, version, database check, free disk space, uptime and time — no user
  data, file paths, tokens, counts or messages; it is sent with
  `Cache-Control: no-store`. The watchdog makes no outbound request except to
  the operator-configured health URL (localhost by default), makes no AI calls,
  and writes only check names, levels, counts and health details to a separate
  `data/sentinel.db`. It never copies papers, documents, notes, profiles or
  emails into that log. Backups are verified SQLite copies; old backups are not
  deleted automatically. Bounded restart requires an operator-supplied JSON
  command, is never run through a shell, and aborts if the threshold, cooldown
  or daily cap is not met. The Settings card is read-only.
- **ORCID public-record import (Phase 5, v0.9.3)**: user-triggered and
  **consent-gated**. After the user confirms the dialog, only the normalized
  ORCID iD is transmitted over HTTPS to `pub.orcid.org/v3.0/{iD}/works`; no
  password, OAuth token, private record data, manuscript, library record or
  document is sent. The iD is checksum-validated, but ORCID **ownership/login**
  is not verified in the beta. Imported public work summaries store title, year,
  venue, DOI and work type with source `orcid` + retrieval time; authors omitted
  by ORCID remain blank and are never inferred. Failures are recorded honestly
  and shown as "ORCID unavailable", never replaced with placeholder
  publications. ORCID rows are provenance only and do not count toward
  Crossref/OpenAlex verification. ORCID's Public API licence is
  **non-commercial** and prohibits continuous polling, so the integration is
  beta-only, makes one request per explicit consent, and must be reviewed,
  licensed or removed before any revenue-generating launch.

## Research-integrity policy (product rule)

- **No AI "humanizer" / detector evasion.** The product will not rewrite
  AI-generated text to make it appear human-written or to defeat AI detectors.
  Doing so misrepresents authorship and conflicts with journal AI-disclosure
  policies.
- **AI assistance must be disclosed.** Authors can record an authorship/AI-use
  declaration (statement + timestamp) and generate a journal-style disclosure.
  This is an attestation, not automated verification and not a guarantee.
- **Similarity is not a plagiarism verdict.** The originality check compares
  only documents the user uploaded, states its coverage limits, and never
  claims web-scale or global plagiarism detection.
- **No fabricated research data.** Papers, metrics, citations, journal facts and
  imported profiles are either sourced (with retrieval date) or labelled
  unavailable/demo. ORCID import uses public records with explicit consent.
- **Web of Science** is not integrated without an institutional licence; the
  free sources are ORCID, Crossref and OpenAlex.

## Known gaps (must close before any external exposure)

| Gap | Plan |
|---|---|
| No HTTPS yet (loopback HTTP today); Secure cookie + HSTS only activate when the app sees HTTPS | Phase 9: Caddy/Let's Encrypt TLS termination in front of the app |
| Throttling and audit are SQLite-backed for a single instance; no reverse-proxy/WAF limit | Add edge rate limits during Phase 9; keep the in-app login/registration limits as defence in depth |
| No malware scanning of uploads | Hook a scanner (e.g. Windows Defender CLI) in Phase 9; sniffing + whitelist today |
| No scheduled backup execution yet | Sentinel can create and verify backups (Phase 4e). Enable its systemd timer (VPS) or Task Scheduler task (local) — see `SENTINEL.md`; no scheduler is installed by default |
| No email delivery, email verification or self-service password recovery | Invite codes and temporary passwords are shared manually; an administrator reset is the only recovery path. Revisit post-beta |
| No org/team model or per-org external-AI switch | Accounts and roles are per user in the beta; organisation policy controls remain post-beta |
| No independent penetration test or legal review yet | Phase 9: staging smoke, security review, qualified legal review of privacy/ToS/DPA drafts |
| ORCID Public API licence is **non-commercial** and prohibits continuous polling | Beta-only, user-triggered integration. Review ORCID terms, obtain permission/licence, or remove the integration before any revenue-generating launch (Phase 9 commercial review) |

## Privacy commitments (design constraints, enforced in later phases)

1. **Manuscripts are confidential**: uploaded documents stay on-device; never
   transmitted to any external AI provider without explicit, per-action user
   consent + provider disclosure; an org-level "external AI off" switch remains
   post-beta (no organisation model yet). Document deletion removes stored files
   from disk immediately.
2. Account + document deletion: implemented (Phase 2). Account ZIP export and
   password-confirmed account deletion: implemented (Phase 7). Configurable
   retention windows remain post-beta.
3. Privacy policy, ToS, DPA, takedown procedure: drafted in Phase 9, then **reviewed
   by a qualified legal professional** — autogenerated text is a draft, not advice.
4. Frameworks to assess before launch: GDPR (EU), India DPDP Act, consumer-
   protection/e-contract rules, AI-transparency requirements, WCAG accessibility.
5. Trading module remains strictly paper-only; never connects to a live broker.

## No-fake-content enforcement

- UI renders only API-stored facts; unbuilt modules show explicit placeholders.
- Future metric displays MUST carry source + retrieval date + verification badge
  (implemented with Phase 3 adapters).
- Tests assert demo-data flagging and event-recording integrity.
